from pydantic import BaseModel


class Citation(BaseModel):
    source_id: str
    snippet: str
    # TODO: Add optional metadata fields (page, section, url, score).


class AnswerPayload(BaseModel):
    answer: str
    citations: list[Citation]
    # TODO: Add confidence and trace fields for observability.
