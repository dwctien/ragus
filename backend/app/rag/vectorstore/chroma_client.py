from __future__ import annotations

from pathlib import Path
import chromadb


class ChromaDBClient:
    """Reusable ChromaDB client wrapper for persistent vector storage."""

    def __init__(self, persist_dir: str | Path = "backend/data/chroma", collection_name: str = "ragus_documents"):
        """Initialize ChromaDB client with persistent storage.
        
        Args:
            persist_dir: Directory for persistent storage (default: backend/data/chroma/)
            collection_name: Name of the collection (default: ragus_documents)
        """
        persist_dir = Path(persist_dir)
        persist_dir.mkdir(parents=True, exist_ok=True)
        print(f"[CHROMA] Initializing ChromaDB with persist_dir: {persist_dir}")
        
        # Initialize ChromaDB persistent client (v0.5+ API)
        self.client = chromadb.PersistentClient(path=str(persist_dir))
        
        # Get or create collection
        self.collection_name = collection_name
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "RAGUS OCR document chunks with embeddings"}
        )
        print(f"[CHROMA] Collection '{collection_name}' ready")
    
    def add_chunks(self, chunks: list[dict], embeddings: list[list[float]]) -> None:
        """Store chunk text, embeddings, and metadata in ChromaDB.
        
        Args:
            chunks: List of chunk dicts with 'chunk_id', 'text', 'source', 'page'
            embeddings: List of embedding vectors (one per chunk)
        """
        if not chunks or not embeddings:
            print("[CHROMA] Skipping add_chunks: empty input")
            return
        
        if len(chunks) != len(embeddings):
            raise ValueError(f"Chunk count ({len(chunks)}) != embedding count ({len(embeddings)})")
        
        # Prepare data for ChromaDB
        ids = [chunk["chunk_id"] for chunk in chunks]
        documents = [chunk["text"] for chunk in chunks]
        
        # Store metadata: chunk_id, source, page
        metadatas = [
            {
                "chunk_id": chunk.get("chunk_id", ""),
                "source": chunk.get("source", ""),
                "page": int(chunk.get("page", 0)),
            }
            for chunk in chunks
        ]
        
        # Add to collection
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        
        print(f"[CHROMA] Inserted {len(chunks)} chunks")
        print(f"[CHROMA] Collection size: {self.collection.count()}")
    
    def query(self, query_embedding: list[float], top_k: int = 5) -> list[dict]:
        """Retrieve top-k most similar chunks using semantic similarity.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return (default: 5)
        
        Returns:
            List of dicts with 'text', 'score', 'metadata'
        """
        if not query_embedding:
            raise ValueError("Query embedding cannot be empty")
        
        # Query the collection
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "distances", "metadatas"]
        )
        
        # Format results: convert distances to similarity scores (1 - distance)
        retrieved = []
        if results and results["documents"] and len(results["documents"]) > 0:
            for i, doc in enumerate(results["documents"][0]):
                distance = results["distances"][0][i]
                similarity = 1 - distance  # Convert euclidean distance to similarity
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                
                retrieved.append({
                    "text": doc,
                    "score": float(similarity),
                    "metadata": metadata,
                })
        
        # Debug output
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
    def create_client(persist_dir: str | Path = "backend/data/chroma", collection_name: str = "ragus_documents") -> ChromaDBClient:
        """Create and return a configured ChromaDB client.
        
        Args:
            persist_dir: Directory for persistent storage
            collection_name: Name of the collection
        
        Returns:
            Initialized ChromaDBClient instance
        """
        return ChromaDBClient(persist_dir=persist_dir, collection_name=collection_name)
