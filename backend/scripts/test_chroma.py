from __future__ import annotations

import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.rag.chunking.chunker import chunk_pages
from app.rag.parsers.pdf_parser import parse_pdf
from app.rag.embeddings.embedding_service import EmbeddingService
from app.rag.vectorstore.chroma_client import ChromaDBClient


def find_pdf() -> Path:
    """Find the first PDF file in backend/data directory."""
    data_dir = BACKEND_DIR / "data"
    pdf_files = sorted(data_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {data_dir}")
    return pdf_files[0]


def main() -> int:
    # Step 1: Load PDF and generate chunks
    pdf_path = find_pdf()
    print(f"[TEST] Loading PDF: {pdf_path}")
    
    pages = parse_pdf(str(pdf_path))
    chunks = chunk_pages(pages, source=pdf_path.name, debug=False)
    print(f"[TEST] Generated {len(chunks)} chunks from PDF\n")
    
    if len(chunks) == 0:
        print("[TEST] ERROR: No chunks generated. Exiting.")
        return 1
    
    # Step 2: Initialize embedding service
    print("[TEST] Initializing embedding service...")
    embedding_service = EmbeddingService(model_name="BAAI/bge-m3")
    
    # Step 3: Extract text from chunks and generate embeddings
    chunk_texts = [chunk["text"] for chunk in chunks]
    print(f"[TEST] Generating embeddings for {len(chunk_texts)} chunks...")
    chunk_embeddings = embedding_service.embed_documents(chunk_texts)
    print()
    
    # Step 4: Initialize ChromaDB client
    print("[TEST] Initializing ChromaDB client...")
    chroma_persist_dir = BACKEND_DIR / "data" / "chroma"
    chroma_client = ChromaDBClient(persist_dir=chroma_persist_dir, collection_name="ragus_documents")
    print()
    
    # Step 5: Reset collection and add chunks
    print("[TEST] Resetting collection and storing chunks...")
    chroma_client.reset_collection()
    chroma_client.add_chunks(chunks, chunk_embeddings)
    print()
    
    # Step 6: Execute Vietnamese semantic queries
    queries = [
        "điểm rèn luyện loại xuất sắc là bao nhiêu",
        "hiến máu có được cộng điểm rèn luyện không",
        "điểm rèn luyện xét tốt nghiệp",
    ]
    
    print("[TEST] Executing Vietnamese semantic queries...")
    print("=" * 80)
    
    for query in queries:
        print(f"\nQuery: '{query}'")
        query_embedding = embedding_service.embed_query(query)
        
        # Retrieve similar chunks
        results = chroma_client.query(query_embedding, top_k=3)
        
        if not results:
            print("  [No results found]")
    
    print("\n" + "=" * 80)
    
    # Step 7: Summary statistics
    stats = chroma_client.get_collection_stats()
    print(f"\n[TEST] ChromaDB Collection Stats:")
    print(f"  Collection: {stats['collection_name']}")
    print(f"  Total chunks stored: {stats['total_chunks']}")
    print(f"  Embedding dimension: {len(chunk_embeddings[0])}")
    print(f"\n[TEST] ChromaDB persistence test completed successfully!")
    print(f"[TEST] Persistent storage directory: {chroma_persist_dir}")
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
