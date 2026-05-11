from __future__ import annotations

import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.rag.chunking.chunker import chunk_pages
from app.rag.parsers.pdf_parser import parse_pdf


def find_pdf() -> Path:
    data_dir = BACKEND_DIR / "data"
    pdf_files = sorted(data_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {data_dir}")
    return pdf_files[0]


def main() -> int:
    pdf_path = find_pdf()
    print(f"[CHUNK] file={pdf_path}")

    pages = parse_pdf(str(pdf_path))
    chunks = chunk_pages(pages, source=pdf_path.name, debug=True)

    print(f"[CHUNK] output_chunks={len(chunks)}")
    for chunk in chunks[:5]:
        preview = chunk["text"][:200].replace("\n", " ")
        print(
            f"[CHUNK] id={chunk['chunk_id']} page={chunk['page']} "
            f"source={chunk['source']} size={len(chunk['text'])} preview={preview}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())