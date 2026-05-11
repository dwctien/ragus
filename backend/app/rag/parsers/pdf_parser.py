from __future__ import annotations

import os
import re
from pathlib import Path

from pdf2image import convert_from_path
import pytesseract


def _cleanup_text(text: str) -> str:
    """Normalize line endings and remove excessive whitespace."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"[ \t]+$", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def _get_poppler_path() -> str | None:
    """Get Poppler path from environment variable for PDF image conversion."""
    poppler_path = os.getenv("POPPLER_PATH")
    return poppler_path or None


def _get_tesseract_cmd() -> str | None:
    """Get Tesseract command path from environment variable for OCR."""
    tesseract_cmd = os.getenv("TESSERACT_CMD")
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        return tesseract_cmd
    return None


def parse_pdf(file_path: str) -> list[dict[str, int | str]]:
    """Extract text from PDF pages using OCR; return list of {page, text} dicts."""
    pdf_path = Path(file_path)
    _get_tesseract_cmd()

    images = convert_from_path(
        str(pdf_path),
        poppler_path=_get_poppler_path(),
    )

    print(f"[OCR] pages={len(images)}")

    results: list[dict[str, int | str]] = []
    for page_number, image in enumerate(images, start=1):
        raw_text = pytesseract.image_to_string(image, lang="vie")
        cleaned_text = _cleanup_text(raw_text)
        print(f"[OCR] page={page_number} chars={len(cleaned_text)}")
        print(f"[OCR] page={page_number} preview={cleaned_text[:500]}")
        results.append({"page": page_number, "text": cleaned_text})

    return results
