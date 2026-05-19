from __future__ import annotations

import re
from pathlib import Path


DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200

_BOUNDARY_ENDINGS = (".", ":", ";", "?", "!", "\u3002")
_DOCUMENT_MARKER_RE = re.compile(
    r"^\s*(?:"
    "ch\u01b0\u01a1ng\\b|m\u1ee5c\\b|\u0111i\u1ec1u\\b|"
    "kho\u1ea3n\\b|ph\u1ea7n\\b|"
    r"[IVXLCDM]+\.\s+|"
    r"\d+\.\s+|"
    r"[a-zA-Z]\)\s+"
    r")",
    re.IGNORECASE,
)


def _validate_chunk_settings(chunk_size: int, overlap: int) -> None:
    """Validate chunk size and overlap parameters."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    if overlap < 0:
        raise ValueError("overlap must be greater than or equal to 0")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")


def _normalize_ocr_text(text: str) -> str:
    """Normalize noisy OCR text while preserving useful line boundaries."""
    if not text:
        return ""

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\u00a0", " ")

    lines = []
    for line in normalized.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        lines.append(line)

    normalized = "\n".join(lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _is_probable_boundary(line: str) -> bool:
    """Return whether a noisy OCR line is likely to end or start a text block."""
    clean = re.sub(r"[ \t]+", " ", line).strip()
    if not clean:
        return False

    if _DOCUMENT_MARKER_RE.match(clean):
        return True

    if clean.endswith(_BOUNDARY_ENDINGS):
        return True

    words = clean.split()
    is_short = 2 <= len(words) <= 10 and len(clean) <= 90
    if is_short and not clean.endswith((",", "-", "/")):
        letters = [char for char in clean if char.isalpha()]
        uppercase_ratio = (
            sum(char.isupper() for char in letters) / len(letters) if letters else 0
        )
        has_heading_shape = clean.isupper() or uppercase_ratio >= 0.6
        has_many_digits = sum(char.isdigit() for char in clean) >= 2
        if has_heading_shape or has_many_digits:
            return True

    return False


def _split_into_blocks(text: str) -> list[str]:
    """Split normalized OCR text into paragraph-like or soft line-based blocks."""
    normalized = _normalize_ocr_text(text)
    if not normalized:
        return []

    paragraph_blocks = [
        re.sub(r"\n+", " ", block).strip()
        for block in re.split(r"\n\s*\n", normalized)
        if block.strip()
    ]
    if len(paragraph_blocks) > 1:
        return paragraph_blocks

    blocks: list[str] = []
    current_lines: list[str] = []

    for raw_line in normalized.split("\n"):
        line = raw_line.strip()
        if not line:
            continue

        starts_new_section = bool(_DOCUMENT_MARKER_RE.match(line))
        if current_lines and starts_new_section:
            blocks.append(" ".join(current_lines).strip())
            current_lines = []

        current_lines.append(line)

        if _is_probable_boundary(line):
            blocks.append(" ".join(current_lines).strip())
            current_lines = []

    if current_lines:
        blocks.append(" ".join(current_lines).strip())

    return [block for block in blocks if block]


def _fallback_fixed_chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Generate fixed-size overlapping chunks for oversized or unstructured text."""
    _validate_chunk_settings(chunk_size, overlap)

    clean_text = _normalize_ocr_text(text)
    if not clean_text:
        return []

    step = chunk_size - overlap
    chunks: list[str] = []
    start = 0

    while start < len(clean_text):
        end = min(start + chunk_size, len(clean_text))
        chunk = clean_text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(clean_text):
            break
        start += step

    return chunks


def _merge_blocks(blocks: list[str], chunk_size: int, overlap: int) -> list[str]:
    """Merge OCR-aware blocks into approximately sized chunks with overlap."""
    _validate_chunk_settings(chunk_size, overlap)

    if not blocks:
        return []

    chunks: list[str] = []
    current = ""

    def append_chunk(chunk: str, apply_overlap: bool = True) -> None:
        chunk = chunk.strip()
        if not chunk:
            return
        if apply_overlap and overlap > 0 and chunks:
            prefix = chunks[-1][-overlap:].strip()
            chunk = f"{prefix}\n\n{chunk}".strip() if prefix else chunk
        chunks.append(chunk)

    for block in blocks:
        block = block.strip()
        if not block:
            continue

        if len(block) > chunk_size:
            if current:
                append_chunk(current)
                current = ""
            fixed_chunks = _fallback_fixed_chunks(block, chunk_size, overlap)
            for index, fixed_chunk in enumerate(fixed_chunks):
                append_chunk(fixed_chunk, apply_overlap=index == 0)
            continue

        candidate = block if not current else f"{current}\n\n{block}"
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                append_chunk(current)
            current = block

    if current:
        append_chunk(current)

    return chunks


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Split a single OCR text string into layout-aware overlapping chunks."""
    _validate_chunk_settings(chunk_size, overlap)

    normalized = _normalize_ocr_text(text)
    if not normalized:
        return []

    blocks = _split_into_blocks(normalized)
    if not blocks:
        return _fallback_fixed_chunks(normalized, chunk_size, overlap)

    chunks = _merge_blocks(blocks, chunk_size, overlap)
    return chunks or _fallback_fixed_chunks(normalized, chunk_size, overlap)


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
        page_counts: dict[int, int] = {}
        for chunk in chunk_rows:
            page_number = int(chunk["page"])
            page_counts[page_number] = page_counts.get(page_number, 0) + 1
        print(f"[CHUNK] chunks_by_page={page_counts}")
        for preview_index, chunk in enumerate(chunk_rows[:3], start=1):
            preview = str(chunk["text"])[:200].replace("\n", " ")
            print(
                "[CHUNK] preview="
                f"{preview_index} id={chunk['chunk_id']} page={chunk['page']} "
                f"size={len(chunk['text'])} text={preview}"
            )

    return chunk_rows
