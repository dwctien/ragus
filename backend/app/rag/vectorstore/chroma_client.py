from __future__ import annotations

from pathlib import Path

import chromadb

from app.core.config import settings


class ChromaDBClient:
    """Reusable ChromaDB client wrapper for persistent vector storage."""

    _instances: dict[tuple[str, str], "ChromaDBClient"] = {}

    def __new__(cls, persist_dir: str | Path = settings.RAG_CHROMA_PERSIST_DIRECTORY, collection_name: str = settings.RAG_CHROMA_COLLECTION_NAME) -> "ChromaDBClient":
        persist_path = Path(persist_dir).resolve()
        cache_key = (str(persist_path), collection_name)
        if cache_key not in cls._instances:
            instance = super().__new__(cls)
            instance._cache_key = cache_key
            cls._instances[cache_key] = instance
        return cls._instances[cache_key]

    def __init__(self, persist_dir: str | Path = settings.RAG_CHROMA_PERSIST_DIRECTORY, collection_name: str = settings.RAG_CHROMA_COLLECTION_NAME):
        """Initialize ChromaDB client with persistent storage."""
        if getattr(self, "_initialized", False):
            return

        persist_dir = Path(persist_dir).resolve()
        persist_dir.mkdir(parents=True, exist_ok=True)
        print(f"[CHROMA] Opening collection '{collection_name}' at {persist_dir}")

        self.client = chromadb.PersistentClient(path=str(persist_dir))
        self.collection_name = collection_name
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "RAGUS OCR document chunks with embeddings"}
        )
        self._initialized = True
        print(f"[CHROMA] Collection ready")

    def add_chunks(self, chunks: list[dict], embeddings: list[list[float]]) -> None:
        """Store chunk text, embeddings, and metadata in ChromaDB."""
        if not chunks or not embeddings:
            print("[CHROMA] Skipping add_chunks: empty input")
            return

        if len(chunks) != len(embeddings):
            raise ValueError(f"Chunk count ({len(chunks)}) != embedding count ({len(embeddings)})")

        ids = [chunk["chunk_id"] for chunk in chunks]
        documents = [chunk["text"] for chunk in chunks]

        metadatas = [
            {
                "chunk_id": chunk.get("chunk_id", ""),
                "source": chunk.get("source", ""),
                "page": int(chunk.get("page", 0)),
            }
            for chunk in chunks
        ]

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

        print(f"[CHROMA] Inserted {len(chunks)} chunks")
        print(f"[CHROMA] Collection size: {self.collection.count()}")
    
    def query(self, query_embedding: list[float], top_k: int = 8) -> list[dict]:
        """Retrieve top-k most similar chunks using semantic similarity."""
        if not query_embedding:
            raise ValueError("Query embedding cannot be empty")

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "distances", "metadatas"]
        )

        retrieved = []
        if results and results["documents"] and len(results["documents"]) > 0:
            for i, doc in enumerate(results["documents"][0]):
                distance = results["distances"][0][i]
                similarity = 1 - distance
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}

                retrieved.append({
                    "text": doc,
                    "score": float(similarity),
                    "metadata": metadata,
                })

        print(f"[CHROMA] Query retrieved {len(retrieved)} results")
        for rank, result in enumerate(retrieved, 1):
            preview = result["text"][:80].replace("\n", " ")
            print(f"  #{rank} (score: {result['score']:.4f}) - {preview}...")
        
        return retrieved
    
    def reset_collection(self) -> None:
        """Clear collection for debugging and reindexing."""
        self.client.delete_collection(name=self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "RAGUS OCR document chunks with embeddings"}
        )
        print(f"[CHROMA] Collection '{self.collection_name}' reset (cleared)")
    
    def get_collection_stats(self) -> dict:
        """Get collection statistics for debugging."""
        count = self.collection.count()
        return {
            "collection_name": self.collection_name,
            "total_chunks": count,
        }


class ChromaClientFactory:
    @staticmethod
    def create_client(persist_dir: str | Path = settings.RAG_CHROMA_PERSIST_DIRECTORY, collection_name: str = settings.RAG_CHROMA_COLLECTION_NAME) -> ChromaDBClient:
        """Create and return a configured ChromaDB client."""
        return ChromaDBClient(persist_dir=persist_dir, collection_name=collection_name)


_chroma_client: ChromaDBClient | None = None


def get_chroma_client() -> ChromaDBClient:
    """Return the shared ChromaDB client, opening the collection only on demand."""
    global _chroma_client

    if _chroma_client is None:
        # Opening the persistent collection can touch disk and should happen in a
        # request path, not during FastAPI import/startup while Render is scanning
        # for an open port.
        print("[CHROMA] Lazy-opening ChromaDB client...")
        _chroma_client = ChromaDBClient(
            persist_dir=settings.RAG_CHROMA_PERSIST_DIRECTORY,
            collection_name=settings.RAG_CHROMA_COLLECTION_NAME,
        )

    return _chroma_client
