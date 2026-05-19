from __future__ import annotations

import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

from app.rag.chunking.chunker import chunk_pages
from app.rag.embeddings.embedding_service import EmbeddingService
from app.rag.parsers.pdf_parser import parse_pdf
from app.rag.vectorstore.chroma_client import ChromaDBClient


COLLECTION_NAME = "ragus_documents"
EMBEDDING_MODEL = "BAAI/bge-m3"


def find_pdfs() -> list[Path]:
    """Find all PDF files in backend/data."""
    data_dir = BACKEND_DIR / "data"
    pdf_files = sorted(data_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {data_dir}")
    return pdf_files


def ingest_pdfs(pdf_paths: list[Path]) -> list[dict]:
    """Parse PDFs and convert OCR pages into chunks."""
    all_chunks = []

    for index, pdf_path in enumerate(pdf_paths, start=1):
        print(f"[INGEST] Processing PDF {index}/{len(pdf_paths)}: {pdf_path.name}")

        pages = parse_pdf(str(pdf_path))
        print(f"[INGEST] Parsed pages: {len(pages)}")

        chunks = chunk_pages(pages, source=pdf_path.name, debug=False)
        print(f"[INGEST] Generated chunks: {len(chunks)}\n")

        all_chunks.extend(chunks)

    return all_chunks


def main() -> int:
    pdf_paths = find_pdfs()
    print(f"[INGEST] PDFs found: {len(pdf_paths)}")

    all_chunks = ingest_pdfs(pdf_paths)
    print(f"[INGEST] Total chunks generated: {len(all_chunks)}\n")

    if len(all_chunks) == 0:
        print("[INGEST] ERROR: No chunks generated across all PDFs. Exiting.")
        return 1

    print(f"[INGEST] Initializing embedding service: {EMBEDDING_MODEL}")
    embedding_service = EmbeddingService(model_name=EMBEDDING_MODEL)

    chunk_texts = [chunk["text"] for chunk in all_chunks]
    print(f"[INGEST] Generating embeddings for {len(chunk_texts)} chunks...")
    chunk_embeddings = embedding_service.embed_documents(chunk_texts)
    embedding_dimension = len(chunk_embeddings[0])
    print(f"[INGEST] Embedding dimension: {embedding_dimension}\n")

    chroma_persist_dir = BACKEND_DIR / "data" / "chroma"
    print(f"[INGEST] ChromaDB persist directory: {chroma_persist_dir}")
    print(f"[INGEST] Opening ChromaDB collection: {COLLECTION_NAME}")
    chroma_client = ChromaDBClient(
        persist_dir=chroma_persist_dir,
        collection_name=COLLECTION_NAME,
    )

    print("[INGEST] Resetting collection and storing chunks...")
    chroma_client.reset_collection()
    chroma_client.add_chunks(all_chunks, chunk_embeddings)

    stats = chroma_client.get_collection_stats()
    print("\n[INGEST] ChromaDB Collection Stats:")
    print(f"  Collection: {stats['collection_name']}")
    print(f"  PDF files indexed: {len(pdf_paths)}")
    print(f"  Total chunks generated: {len(all_chunks)}")
    print(f"  Total chunks stored: {stats['total_chunks']}")
    print(f"  Embedding dimension: {embedding_dimension}")
    print(f"  ChromaDB persist directory: {chroma_persist_dir}")
    print("\n[INGEST] Document ingestion completed successfully.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
