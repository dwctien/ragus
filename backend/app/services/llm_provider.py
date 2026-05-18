from __future__ import annotations

import logging
from typing import Protocol

import google.generativeai as genai

from app.core.config import settings


logger = logging.getLogger(__name__)
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


class LLMProvider(Protocol):
    # Define the minimal generation contract for pluggable LLM providers.
    def generate(self, prompt: str) -> str:
        ...


class OpenAIProvider:
    def generate(self, prompt: str) -> str:
        # OpenAI support is intentionally not used for grounded RAG answers here.
        raise NotImplementedError("OpenAI provider is not implemented yet.")


class GeminiProvider:
    # Create a Gemini client backed by the configured API key.
    def __init__(self, model_name: str = DEFAULT_GEMINI_MODEL) -> None:
        api_key = settings.GEMINI_API_KEY.strip()
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")

        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(model_name)

    def generate(self, prompt: str) -> str:
        # Send a grounded prompt to Gemini and return the generated text.
        try:
            response = self._model.generate_content(prompt)
        except Exception as exc:
            logger.exception("Gemini API request failed.")
            raise RuntimeError("Gemini API request failed.") from exc

        text = getattr(response, "text", "")
        if text:
            return str(text).strip()

        raise RuntimeError("Gemini API returned an empty response.")


_gemini_provider: GeminiProvider | None = None


def _get_gemini_provider() -> GeminiProvider:
    global _gemini_provider

    if _gemini_provider is None:
        _gemini_provider = GeminiProvider()

    return _gemini_provider


def _format_context(retrieved_chunks: list[dict]) -> str:
    if not retrieved_chunks:
        return "Không có ngữ cảnh truy xuất."

    sections: list[str] = []
    for index, chunk in enumerate(retrieved_chunks, start=1):
        metadata = chunk.get("metadata") or {}
        source = str(metadata.get("source", ""))
        page = int(metadata.get("page", 0) or 0)
        chunk_id = str(metadata.get("chunk_id", ""))
        text = str(chunk.get("text", "")).strip()

        sections.append(
            "\n".join(
                [
                    f"[Chunk {index}]",
                    f"source: {source}",
                    f"page: {page}",
                    f"chunk_id: {chunk_id}",
                    "text:",
                    text,
                ]
            )
        )

    return "\n\n".join(sections)


def _build_prompt(query: str, retrieved_chunks: list[dict]) -> str:
    context = _format_context(retrieved_chunks)
    return (
        "You are a question-answering system that responds using only the retrieved document context. "
        "Use only the information provided in the CONTEXT section. "
        "Do not invent facts, make assumptions, or add outside knowledge. "
        "If the context is not sufficient to answer accurately, clearly state that the retrieved documents do not contain enough information. "
        "Answer in Vietnamese. Keep the response concise, objective, and factual. "
        "Each main point should include a lightweight citation in the form [Nguồn: page X, source Y, chunk_id Z]. "
        f"\n\nCÂU HỎI:\n{query}\n\nNGỮ CẢNH:\n{context}\n\nTRẢ LỜI:"
    )


def _build_citation_suffix(retrieved_chunks: list[dict]) -> str:
    sources: list[str] = []
    seen: set[tuple[str, int, str]] = set()

    for chunk in retrieved_chunks:
        metadata = chunk.get("metadata") or {}
        source = str(metadata.get("source", ""))
        page = int(metadata.get("page", 0) or 0)
        chunk_id = str(metadata.get("chunk_id", ""))
        key = (source, page, chunk_id)

        if key in seen:
            continue

        seen.add(key)
        sources.append(f"[Nguồn: page {page}, {source}, chunk_id {chunk_id}]")

        if len(sources) >= 2:
            break

    return " ".join(sources)


def generate_answer(query: str, retrieved_chunks: list[dict]) -> str:
    # Generate a grounded Vietnamese answer from retrieved document chunks.
    normalized_query = query.strip()
    if not normalized_query:
        raise ValueError("Query cannot be empty.")

    provider = _get_gemini_provider()
    prompt = _build_prompt(normalized_query, retrieved_chunks)
    answer = provider.generate(prompt)

    if "[Nguồn:" not in answer and retrieved_chunks:
        citation_suffix = _build_citation_suffix(retrieved_chunks)
        if citation_suffix:
            answer = f"{answer}\n\n{citation_suffix}"

    return answer
