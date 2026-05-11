from __future__ import annotations

from pathlib import Path


DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200


def _validate_chunk_settings(chunk_size: int, overlap: int) -> None:
    """Validate chunk size and overlap parameters."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    if overlap < 0:
        raise ValueError("overlap must be greater than or equal to 0")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")


def _iter_chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Generate fixed-size overlapping chunks from text."""
    _validate_chunk_settings(chunk_size, overlap)

    if not text:
        return []

    step = chunk_size - overlap
    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end]
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start += step

    return chunks


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Split a single text string into fixed-size overlapping chunks."""
    return _iter_chunks(text, chunk_size, overlap)


def chunk_pages(
    pages: list[dict[str, int | str]],
    source: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
    debug: bool = False,
) -> list[dict[str, int | str]]:
    """Convert OCR pages into chunks with metadata (chunk_id, page, source, text)."""
    source_name = Path(source).name if source else "unknown_source"
    chunk_rows: list[dict[str, int | str]] = []

    for page in pages:
        page_number = int(page.get("page", 0))
        page_text = page.get("text", "")
        if not isinstance(page_text, str):
            page_text = str(page_text)

        page_chunks = chunk_text(page_text, chunk_size=chunk_size, overlap=overlap)
        for chunk_index, chunk in enumerate(page_chunks, start=1):
            chunk_rows.append(
                {
                    "chunk_id": f"{source_name}:p{page_number:04d}:c{chunk_index:04d}",
                    "text": chunk,
                    "source": source_name,
                    "page": page_number,
                }
            )

    if debug:
        print(f"[CHUNK] source={source_name} pages={len(pages)} total_chunks={len(chunk_rows)}")
        print(f"[CHUNK] chunk_sizes={[len(chunk['text']) for chunk in chunk_rows]}")
        for preview_index, chunk in enumerate(chunk_rows[:3], start=1):
            preview = str(chunk["text"])[:200].replace("\n", " ")
            print(
                "[CHUNK] preview="
                f"{preview_index} id={chunk['chunk_id']} page={chunk['page']} "
                f"size={len(chunk['text'])} text={preview}"
            )

    return chunk_rows
