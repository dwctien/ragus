from __future__ import annotations

from app.core.config import settings
from app.rag.embeddings.embedding_service import get_embedding_service
from app.rag.vectorstore.chroma_client import ChromaDBClient


DEFAULT_TOP_K = 8


def _normalize_metadata(metadata: dict | None) -> dict:
    if metadata is None:
        metadata = {}

    return {
        "chunk_id": str(metadata.get("chunk_id", "")),
        "source": str(metadata.get("source", "")),
        "page": int(metadata.get("page", 0)),
    }


def retrieve(query: str, top_k: int = DEFAULT_TOP_K) -> list[dict]:
    """Execute semantic retrieval for a user query and return top-k chunks."""
    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than 0.")

    print(f"[RETRIEVAL] Query: {query}")

    embedding_service = get_embedding_service()
    query_embedding = embedding_service.embed_query(query)
    print(f"[RETRIEVAL] Query embedding dimension: {len(query_embedding)}")

    chroma_client = ChromaDBClient(
        persist_dir=settings.RAG_CHROMA_PERSIST_DIRECTORY,
        collection_name=settings.RAG_CHROMA_COLLECTION_NAME,
    )
    raw_results = chroma_client.query(query_embedding=query_embedding, top_k=top_k)

    retrieved = [
        {
            "text": str(item.get("text", "")),
            "score": float(item.get("score", 0.0)),
            "metadata": _normalize_metadata(item.get("metadata")),
        }
        for item in raw_results
    ]

    print(f"[RETRIEVAL] Top-{top_k} retrieved chunks: {len(retrieved)}")
    print(f"[RETRIEVAL] Similarity scores: {[round(item['score'], 4) for item in retrieved]}")

    return retrieved
