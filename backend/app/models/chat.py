from pydantic import BaseModel, Field


class RetrievalMetadata(BaseModel):
    chunk_id: str = Field(default="")
    source: str = Field(default="")
    page: int = Field(default=0)


class RetrievalResult(BaseModel):
    text: str
    score: float
    metadata: RetrievalMetadata


class RetrievalResponse(BaseModel):
    query: str
    results: list[RetrievalResult]
