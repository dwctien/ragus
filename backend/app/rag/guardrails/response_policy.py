from __future__ import annotations

import re


UNCERTAINTY_PHRASES: tuple[str, ...] = (
    "không đủ thông tin",
    "không tìm thấy",
    "không đề cập",
    "không chứa thông tin",
    "không chứa đủ thông tin",
    "chưa có thông tin",
    "không thể xác nhận",
    "không rõ",
    "không có quy định rõ",
)

OFFICE_RULES: dict[str, str] = {
    "học bổng": "Phòng Công tác Sinh viên",
    "điểm rèn luyện": "Phòng Công tác Sinh viên",
    "công tác sinh viên": "Phòng Công tác Sinh viên",
    "học phí": "Phòng Kế hoạch - Tài chính",
    "miễn giảm học phí": "Phòng Kế hoạch - Tài chính",
    "tín chỉ": "Phòng Đào tạo",
    "đăng ký môn": "Phòng Đào tạo",
    "tốt nghiệp": "Phòng Đào tạo",
    "đào tạo": "Phòng Đào tạo",
}

GENERIC_OFFICE_RECOMMENDATION = (
    "Bạn nên liên hệ bộ phận phụ trách của nhà trường để được xác nhận chính thức."
)

_CHUNK_ID_PATTERN = re.compile(
    r",?\s*chunk_id\s*[:=]?\s*[^\]\n]+",
    flags=re.IGNORECASE,
)
_PARSEABLE_CITATION_PATTERN = re.compile(
    r"\[Nguồn:\s*(?:page|trang)\s+\d+(?:\s*[-–]\s*\d+)?,\s*(?:source\s*[:=]?\s*)?[^,\]]+"
    r"(?:,\s*chunk_id\s*[:=]?\s*[^\]]+)?\]",
    flags=re.IGNORECASE,
)
_SOURCE_BLOCK_PATTERN = re.compile(r"\[Nguồn:\s*([^\]]+)\]", flags=re.IGNORECASE)
_SOURCE_ENTRY_PATTERN = re.compile(
    r"(?:page|trang)\s+(\d+)(?:\s*[-–]\s*\d+)?,\s*(?:source\s*[:=]?\s*)?"
    r"([^;\]]+?)(?=;\s*(?:page|trang)\s+\d+|$)",
    flags=re.IGNORECASE,
)

_AMBIGUOUS_REWRITES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"\btài liệu này\s+không\s+đề\s+cập\s+rõ",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không đề cập rõ",
    ),
    (
        re.compile(
            r"\btài liệu này\s+không\s+đề\s+cập",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không đề cập rõ",
    ),
    (
        re.compile(
            r"\bcác\s+tài\s+liệu\s+được\s+cung\s+cấp\s+không\s+đề\s+cập\s+rõ",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không đề cập rõ",
    ),
    (
        re.compile(
            r"\bcác\s+tài\s+liệu\s+được\s+cung\s+cấp\s+không\s+đề\s+cập",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không đề cập rõ",
    ),
    (
        re.compile(
            r"\btài liệu\s+được\s+cung\s+cấp\s+không\s+đề\s+cập\s+rõ",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không đề cập rõ",
    ),
    (
        re.compile(
            r"\btài liệu\s+được\s+cung\s+cấp\s+không\s+đề\s+cập",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không đề cập rõ",
    ),
    (
        re.compile(
            r"\bcác\s+tài\s+liệu\s+được\s+cung\s+cấp\s+không\s+đủ\s+thông\s+tin",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi chưa đủ thông tin",
    ),
    (
        re.compile(
            r"\btài liệu\s+được\s+cung\s+cấp\s+không\s+đủ\s+thông\s+tin",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi chưa đủ thông tin",
    ),
    (
        re.compile(
            r"\bcác\s+tài\s+liệu\s+được\s+cung\s+cấp\s+không\s+chứa\s+thông\s+tin",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không chứa thông tin",
    ),
    (
        re.compile(
            r"\btài liệu\s+được\s+cung\s+cấp\s+không\s+chứa\s+thông\s+tin",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không chứa thông tin",
    ),
    (
        re.compile(
            r"\bcác\s+tài\s+liệu\s+được\s+cung\s+cấp\s+không\s+chứa\s+đủ\s+thông\s+tin",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không chứa đủ thông tin",
    ),
    (
        re.compile(
            r"\btài liệu\s+được\s+cung\s+cấp\s+không\s+chứa\s+đủ\s+thông\s+tin",
            flags=re.IGNORECASE,
        ),
        "Các tài liệu hiện có của tôi không chứa đủ thông tin",
    ),
)


def contains_uncertainty(answer: str) -> bool:
    """Return True when an answer signals missing or uncertain information."""
    normalized_answer = answer.casefold()
    return any(phrase.casefold() in normalized_answer for phrase in UNCERTAINTY_PHRASES)


def infer_responsible_office(query: str) -> str | None:
    """Infer the most relevant university office from simple query keywords."""
    normalized_query = query.casefold()

    for keyword, office in OFFICE_RULES.items():
        if keyword.casefold() in normalized_query:
            return office

    return None


def rewrite_ambiguous_phrasing(answer: str) -> str:
    """Rewrite vague references like "tài liệu này" into clearer user wording."""
    rewritten_answer = answer.strip()

    for pattern, replacement in _AMBIGUOUS_REWRITES:
        rewritten_answer = pattern.sub(replacement, rewritten_answer)

    return rewritten_answer


def remove_internal_retrieval_details(answer: str) -> str:
    """Hide internal retrieval identifiers while preserving readable citations."""
    return _CHUNK_ID_PATTERN.sub("", answer)


def normalize_source_citations(answer: str) -> str:
    """Convert verbose source blocks into parseable citation tokens.

    Gemini sometimes compresses many citations into one block, for example:
    [Nguồn: page 35, file.pdf; page 30, file.pdf]

    The frontend replaces individual citation tokens with source index badges, so
    this guardrail rewrites that block to:
    [Nguồn: page 35, source file.pdf] [Nguồn: page 30, source file.pdf]
    """

    def replace_source_block(match: re.Match[str]) -> str:
        source_entries = match.group(1).strip()
        citations: list[str] = []

        for entry_match in _SOURCE_ENTRY_PATTERN.finditer(source_entries):
            page = int(entry_match.group(1))
            source = entry_match.group(2).strip(" ,.;")
            if not source:
                continue

            citations.append(f"[Nguồn: page {page}, source {source}]")

        return " ".join(citations) if citations else match.group(0)

    return _SOURCE_BLOCK_PATTERN.sub(replace_source_block, answer)


def _has_parseable_citation(answer: str) -> bool:
    return bool(_PARSEABLE_CITATION_PATTERN.search(answer))


def _build_citation_suffix(retrieved_chunks: list[dict]) -> str:
    citations: list[str] = []
    seen: set[tuple[str, int]] = set()

    for chunk in retrieved_chunks:
        metadata = chunk.get("metadata") or {}
        source = str(metadata.get("source", "")).strip()
        page = int(metadata.get("page", 0) or 0)
        key = (source, page)

        if not source or key in seen:
            continue

        seen.add(key)
        citations.append(f"[Nguồn: page {page}, source {source}]")

        if len(citations) >= 2:
            break

    return " ".join(citations)


def _ensure_parseable_citation(answer: str, retrieved_chunks: list[dict]) -> str:
    if _has_parseable_citation(answer) or not retrieved_chunks:
        return answer

    citation_suffix = _build_citation_suffix(retrieved_chunks)
    if not citation_suffix:
        return answer

    return f"{answer}\n\n{citation_suffix}"


def _build_office_recommendation(query: str) -> str:
    office = infer_responsible_office(query)
    if office:
        return f"Bạn nên liên hệ {office} để được xác nhận chính thức."

    return GENERIC_OFFICE_RECOMMENDATION


def _has_office_recommendation(answer: str) -> bool:
    normalized_answer = answer.casefold()
    return "bạn nên liên hệ" in normalized_answer or "liên hệ bộ phận" in normalized_answer


def apply_response_policy(
    query: str,
    answer: str,
    retrieved_chunks: list[dict],
) -> str:
    """Post-process a Gemini draft answer before it is returned to the frontend.

    This policy layer exists to make low-confidence RAG answers clearer and more
    helpful for students. It is intentionally a lightweight response guardrail:
    rule-based string matching, no external classifiers, and no retrieval internals
    exposed in the generated guidance.

    Inline examples:
    - "Tài liệu này không đề cập..." -> "Các tài liệu hiện có của tôi không đề cập rõ..."
    - uncertain scholarship answer -> append "Bạn nên liên hệ Phòng Công tác Sinh viên..."
    """
    normalized_answer = answer.strip()
    if not normalized_answer:
        return normalized_answer

    is_uncertain = contains_uncertainty(normalized_answer) or not retrieved_chunks
    rewritten_answer = remove_internal_retrieval_details(
        rewrite_ambiguous_phrasing(normalized_answer)
    )
    rewritten_answer = normalize_source_citations(rewritten_answer)
    rewritten_answer = _ensure_parseable_citation(rewritten_answer, retrieved_chunks)

    if not is_uncertain or _has_office_recommendation(rewritten_answer):
        return rewritten_answer

    recommendation = _build_office_recommendation(query)
    return f"{rewritten_answer}\n\n{recommendation}"
