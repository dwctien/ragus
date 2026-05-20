from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

from app.rag.embeddings.embedding_service import EmbeddingService
from app.rag.retrieval.pipeline import DEFAULT_TOP_K
from app.rag.vectorstore.chroma_client import ChromaDBClient


COLLECTION_NAME = "ragus_documents"
EMBEDDING_MODEL = "BAAI/bge-m3"
SAMPLE_QUERIES = [
    "trường được thành lập vào năm nào",
    "sinh viên năm cuối có cần phải đăng ký đủ 14 tín chỉ để được xét học bổng không",
    "sinh viên chương trình đại trà được đăng ký tối thiểu và tối đa mấy tín chỉ một học kỳ?",
    "điểm rèn luyện có dùng để xét tốt nghiệp không",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect ChromaDB retrieval results.")
    parser.add_argument("query", nargs="?", help="Vietnamese query to inspect.")
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K, help="Number of chunks to retrieve.")
    parser.add_argument("--full-text", action="store_true", help="Print full chunk text instead of a preview.")
    return parser.parse_args()


def _first_present(item: dict[str, Any], keys: tuple[str, ...]) -> Any:
    for key in keys:
        value = item.get(key)
        if value is not None:
            return value
    return None


def normalize_result(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {
            "text": str(item),
            "score": None,
            "source": "",
            "page": "",
            "chunk_id": "",
        }

    metadata = item.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}

    text = _first_present(item, ("text", "document"))
    score = _first_present(item, ("score", "distance"))
    source = _first_present(item, ("source",)) or metadata.get("source", "")
    page = _first_present(item, ("page",)) or metadata.get("page", "")
    chunk_id = _first_present(item, ("chunk_id",)) or metadata.get("chunk_id", "")

    return {
        "text": "" if text is None else str(text),
        "score": score,
        "source": source,
        "page": page,
        "chunk_id": chunk_id,
    }


def normalize_results(raw_results: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_results, dict):
        return [normalize_result(item) for item in (raw_results or [])]

    documents = raw_results.get("documents") or []
    if not documents:
        return []

    first_documents = documents[0] if documents and isinstance(documents[0], list) else documents
    distances = raw_results.get("distances") or []
    first_distances = distances[0] if distances and isinstance(distances[0], list) else distances
    metadatas = raw_results.get("metadatas") or []
    first_metadatas = metadatas[0] if metadatas and isinstance(metadatas[0], list) else metadatas
    ids = raw_results.get("ids") or []
    first_ids = ids[0] if ids and isinstance(ids[0], list) else ids

    normalized = []
    for index, document in enumerate(first_documents):
        metadata = first_metadatas[index] if index < len(first_metadatas) else {}
        distance = first_distances[index] if index < len(first_distances) else None
        chunk_id = first_ids[index] if index < len(first_ids) else None
        normalized.append(
            normalize_result(
                {
                    "document": document,
                    "distance": distance,
                    "metadata": metadata,
                    "chunk_id": chunk_id,
                }
            )
        )
    return normalized


def format_text(text: str, full_text: bool) -> str:
    if full_text:
        return text

    preview = text[:700]
    if len(text) > 700:
        preview += "..."
    return preview


def inspect_query(
    query: str,
    *,
    top_k: int,
    full_text: bool,
    embedding_service: EmbeddingService,
    chroma_client: ChromaDBClient,
) -> None:
    print("=" * 100)
    print(f"Query: {query}")
    print(f"Top-k: {top_k}")

    query_embedding = embedding_service.embed_query(query)
    results = normalize_results(chroma_client.query(query_embedding=query_embedding, top_k=top_k))

    if not results:
        print("[INSPECT] No retrieval results found.")
        return

    for rank, raw_item in enumerate(results, start=1):
        item = normalize_result(raw_item)
        score = item["score"]
        score_text = "n/a" if score is None else str(score)
        if isinstance(score, (int, float)):
            score_text = f"{float(score):.4f}"

        print(f"\nRank: {rank}")
        print(f"Score/distance: {score_text}")
        print(f"Source: {item['source']}")
        print(f"Page: {item['page']}")
        print(f"Chunk ID: {item['chunk_id']}")
        print("Text:")
        print(format_text(item["text"], full_text))


def main() -> int:
    args = parse_args()
    if args.top_k <= 0:
        raise ValueError("--top-k must be greater than 0.")

    chroma_persist_dir = BACKEND_DIR / "data" / "chroma"
    print(f"[INSPECT] Embedding model: {EMBEDDING_MODEL}")
    print(f"[INSPECT] ChromaDB persist directory: {chroma_persist_dir}")
    print(f"[INSPECT] Collection: {COLLECTION_NAME}")

    embedding_service = EmbeddingService(model_name=EMBEDDING_MODEL)
    chroma_client = ChromaDBClient(
        persist_dir=chroma_persist_dir,
        collection_name=COLLECTION_NAME,
    )

    queries = [args.query] if args.query else SAMPLE_QUERIES
    for query in queries:
        inspect_query(
            query,
            top_k=args.top_k,
            full_text=args.full_text,
            embedding_service=embedding_service,
            chroma_client=chroma_client,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
