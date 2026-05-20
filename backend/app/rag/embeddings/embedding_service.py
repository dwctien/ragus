from __future__ import annotations

from sentence_transformers import SentenceTransformer

from app.core.config import settings


class EmbeddingService:
    """Service for generating semantic embeddings from text using sentence-transformers."""

    _instance: "EmbeddingService" | None = None
    _model: SentenceTransformer | None = None
    _loaded_model_name: str | None = None

    def __new__(cls, model_name: str = settings.RAG_EMBEDDING_MODEL_NAME) -> "EmbeddingService":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, model_name: str = settings.RAG_EMBEDDING_MODEL_NAME) -> None:
        """Initialize the embedding service with a specific model."""
        if getattr(self, "_initialized", False):
            return

        self.model_name = model_name
        if EmbeddingService._model is None:
            print(f"[EMBEDDING] Loading model: {self.model_name}")
            EmbeddingService._model = SentenceTransformer(self.model_name)
            embedding_dim = EmbeddingService._model.get_sentence_embedding_dimension()
            EmbeddingService._loaded_model_name = self.model_name
            print(f"[EMBEDDING] Ready (dimension: {embedding_dim})")

        self._initialized = True

    def _get_model(self) -> SentenceTransformer:
        if EmbeddingService._model is None:
            raise RuntimeError("Model not initialized. Call __init__ first.")
        return EmbeddingService._model

    def _to_list(self, embedding: object) -> list[float]:
        return embedding.tolist() if hasattr(embedding, "tolist") else list(embedding)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for document chunks."""
        if not texts:
            return []

        embeddings = self._get_model().encode(texts, convert_to_tensor=False)
        embeddings_list = self._to_list(embeddings)
        print(f"[EMBEDDING] Generated {len(embeddings_list)} embeddings")
        return embeddings_list

    def embed_query(self, query: str) -> list[float]:
        """Generate embedding for a retrieval query."""
        if not query:
            raise ValueError("Query cannot be empty.")

        embedding = self._get_model().encode(query, convert_to_tensor=False)
        return self._to_list(embedding)


_embedding_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    """Return the shared embedding service, loading the model only when needed."""
    global _embedding_service

    if _embedding_service is None:
        # Keep FastAPI startup lightweight so uvicorn can bind the port immediately.
        # Free-tier hosts such as Render may fail deployment if the large embedding
        # model is loaded during import/startup before the port scanner sees the app.
        print("[EMBEDDING] Lazy-loading embedding model...")
        _embedding_service = EmbeddingService(model_name=settings.RAG_EMBEDDING_MODEL_NAME)

    return _embedding_service
