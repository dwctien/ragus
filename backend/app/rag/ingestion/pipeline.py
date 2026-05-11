from fastapi import UploadFile


async def run_ingestion_pipeline(file: UploadFile) -> None:
    # TODO: Route by mime type to parser (PDF/HTML/etc.).
    # TODO: Chunk parsed text and compute embeddings.
    # TODO: Upsert chunks + metadata into Chroma.
    _ = file
    return None
