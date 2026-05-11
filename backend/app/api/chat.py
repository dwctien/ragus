from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.rag.retrieval.pipeline import run_retrieval_pipeline


router = APIRouter()


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)


class Citation(BaseModel):
    source_id: str
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    # TODO: Add auth/rate-limit and request tracing.
    # TODO: Route query through provider abstraction (OpenAI/Gemini).
    result = run_retrieval_pipeline(query=request.query)
    return ChatResponse(answer=result["answer"], citations=result["citations"])
