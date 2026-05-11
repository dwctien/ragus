import logging

from fastapi import APIRouter, HTTPException, Query, status

from app.models.chat import RetrievalResponse, RetrievalResult
from app.rag.retrieval.pipeline import retrieve


router = APIRouter()
logger = logging.getLogger(__name__)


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
