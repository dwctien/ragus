from __future__ import annotations

import json
import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.rag.parsers.pdf_parser import parse_pdf


def find_pdf() -> Path:
    data_dir = BACKEND_DIR / "data"
    pdf_files = sorted(data_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {data_dir}")
    return pdf_files[0]


def main() -> int:
    pdf_path = find_pdf()
    print(f"[OCR] file={pdf_path}")
    results = parse_pdf(str(pdf_path))
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())