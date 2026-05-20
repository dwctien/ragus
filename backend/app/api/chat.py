import logging

from fastapi import APIRouter, HTTPException, Query, status

from app.models.chat import AnswerResponse, RetrievalResponse, RetrievalResult, SourceReference
from app.rag.guardrails.response_policy import apply_response_policy


router = APIRouter()
logger = logging.getLogger(__name__)


def _build_source_references(retrieved_chunks: list[dict]) -> list[SourceReference]:
    seen: set[tuple[str, int, str]] = set()
    sources: list[SourceReference] = []

    for chunk in retrieved_chunks:
        metadata = chunk.get("metadata") or {}
        source = str(metadata.get("source", ""))
        page = int(metadata.get("page", 0) or 0)
        chunk_id = str(metadata.get("chunk_id", ""))
        key = (source, page, chunk_id)

        if key in seen:
            continue

        seen.add(key)
        sources.append(SourceReference(source=source, page=page, chunk_id=chunk_id))

    return sources


@router.get("/retrieve", response_model=RetrievalResponse)
def retrieve_chunks(q: str = Query(..., min_length=1, description="Vietnamese query string")) -> RetrievalResponse:
    # Expose semantic retrieval as a stable HTTP endpoint.
    query = q.strip()
    if not query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query cannot be empty.",
        )

    try:
        # Import retrieval only when a request needs it so FastAPI startup does
        # not import sentence-transformers/ChromaDB before uvicorn binds a port.
        from app.rag.retrieval.pipeline import retrieve

        results = retrieve(query=query)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Retrieval failed for query: %s", query)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Retrieval failed.",
        ) from exc

    return RetrievalResponse(
        query=query,
        results=[RetrievalResult(**item) for item in results],
    )


@router.get("/ask", response_model=AnswerResponse)
def ask_question(q: str = Query(..., min_length=1, description="Vietnamese query string")) -> AnswerResponse:
    # Generate a grounded Vietnamese answer from retrieved context.
    query = q.strip()
    if not query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query cannot be empty.",
        )

    try:
        # Import retrieval only when a request needs it so FastAPI startup does
        # not import sentence-transformers/ChromaDB before uvicorn binds a port.
        from app.rag.retrieval.pipeline import retrieve

        retrieved_chunks = retrieve(query=query)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Retrieval failed for query: %s", query)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Retrieval failed.",
        ) from exc

    try:
        # Gemini is initialized lazily inside generate_answer; importing it here
        # keeps startup lightweight on free-tier hosts such as Render.
        from app.services.llm_provider import generate_answer

        draft_answer = generate_answer(query=query, retrieved_chunks=retrieved_chunks)
        answer = apply_response_policy(
            query=query,
            answer=draft_answer,
            retrieved_chunks=retrieved_chunks,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        logger.exception("Gemini generation failed for query: %s", query)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Answer generation failed for query: %s", query)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Answer generation failed.",
        ) from exc

    return AnswerResponse(
        query=query,
        answer=answer,
        sources=_build_source_references(retrieved_chunks),
    )
