from __future__ import annotations

import sys
from pathlib import Path
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.rag.chunking.chunker import chunk_pages
from app.rag.parsers.pdf_parser import parse_pdf
from app.rag.embeddings.embedding_service import EmbeddingService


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
    print(f"[TEST] Generated {len(chunks)} chunks from PDF")
    
    if len(chunks) == 0:
        print("[TEST] ERROR: No chunks generated. Exiting.")
        return 1
    
    # Step 2: Initialize embedding service
    print("\n[TEST] Initializing embedding service...")
    service = EmbeddingService(model_name="BAAI/bge-m3")
    
    # Step 3: Extract text from chunks and generate embeddings
    chunk_texts = [chunk["text"] for chunk in chunks]
    print(f"[TEST] Generating embeddings for {len(chunk_texts)} chunks...")
    chunk_embeddings = service.embed_documents(chunk_texts)
    
    # Step 4: Create test queries and generate query embeddings
    # Using Vietnamese queries to test semantic similarity
    queries = [
        "điểm rèn luyện loại xuất sắc là bao nhiêu",  # Main information in the document
        "hiến máu có được cộng điểm rèn luyện không",  # Numbers and statistics
        "điểm rèn luyện xét tốt nghiệp",  # Definitions and concepts
    ]
    
    print(f"\n[TEST] Testing {len(queries)} Vietnamese queries for semantic similarity...")
    print("=" * 80)
    
    for query in queries:
        print(f"\nQuery: '{query}'")
        query_embedding = service.embed_query(query)
        
        # Calculate cosine similarity between query and each chunk
        query_vec = np.array([query_embedding])
        chunk_vecs = np.array(chunk_embeddings)
        similarities = cosine_similarity(query_vec, chunk_vecs)[0]
        
        # Get top 3 most similar chunks
        top_indices = np.argsort(similarities)[::-1][:3]
        
        print(f"  Top 3 similar chunks:")
        for rank, idx in enumerate(top_indices, 1):
            similarity_score = similarities[idx]
            chunk_text = chunk_texts[idx][:100].replace("\n", " ")
            print(f"    #{rank} (similarity: {similarity_score:.4f}) - {chunk_text}...")
    
    print("\n" + "=" * 80)
    print(f"\n[TEST] Embedding dimension: {len(chunk_embeddings[0])}")
    print(f"[TEST] Total embeddings generated: {len(chunk_embeddings)}")
    print(f"[TEST] Test completed successfully!")
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
