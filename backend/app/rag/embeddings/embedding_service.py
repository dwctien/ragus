class EmbeddingService:
    def __init__(self, model_name: str = "BAAI/bge-m3") -> None:
        self.model_name = model_name

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        # TODO: Load embedding model and generate vectors.
        # TODO: Add batching and fallback handling.
        return []
