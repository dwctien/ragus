from sentence_transformers import SentenceTransformer


class EmbeddingService:
    """Service for generating semantic embeddings from text using sentence-transformers."""

    _model: SentenceTransformer | None = None

    def __init__(self, model_name: str = "BAAI/bge-m3") -> None:
        """Initialize the embedding service with a specific model.
        Args:
            model_name: HuggingFace model identifier. Defaults to BAAI/bge-m3.
        """
        self.model_name = model_name
        if EmbeddingService._model is None:
            print(f"[EMBEDDING] Loading model: {self.model_name}")
            EmbeddingService._model = SentenceTransformer(self.model_name)
            embedding_dim = EmbeddingService._model.get_sentence_embedding_dimension()
            print(f"[EMBEDDING] Model loaded. Embedding dimension: {embedding_dim}")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for document chunks.
        Args:
            texts: List of text strings to embed.   
        Returns:
            List of embedding vectors (each is a list of floats).
        """
        if not texts:
            return []
        
        if EmbeddingService._model is None:
            raise RuntimeError("Model not initialized. Call __init__ first.")
        
        embeddings = EmbeddingService._model.encode(texts, convert_to_tensor=False)
        # Convert numpy array to list of lists
        embeddings_list = embeddings.tolist() if hasattr(embeddings, "tolist") else list(embeddings)
        print(f"[EMBEDDING] Generated {len(embeddings_list)} embeddings")
        return embeddings_list

    def embed_query(self, query: str) -> list[float]:
        """Generate embedding for a retrieval query.
        Args:
            query: Query text to embed.    
        Returns:
            Embedding vector as a list of floats.
        """
        if not query:
            raise ValueError("Query cannot be empty.")
        
        if EmbeddingService._model is None:
            raise RuntimeError("Model not initialized. Call __init__ first.")
        
        embedding = EmbeddingService._model.encode(query, convert_to_tensor=False)
        # Convert numpy array to list
        embedding_list = embedding.tolist() if hasattr(embedding, "tolist") else list(embedding)
        return embedding_list
