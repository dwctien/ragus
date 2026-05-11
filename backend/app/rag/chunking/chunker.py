def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    # TODO: Replace with sentence/token-aware chunking strategy.
    # TODO: Attach stable chunk IDs and offsets for citations.
    _ = (chunk_size, overlap)
    if not text:
        return []
    return [text]
