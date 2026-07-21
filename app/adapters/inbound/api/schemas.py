from __future__ import annotations

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Inbound schema for POST /v1/query."""

    question: str = Field(
        ..., min_length=3, max_length=2000, description="Natural-language question"
    )
    top_k: int = Field(default=5, ge=1, le=20, description="Number of source chunks to retrieve")


class SourceDocument(BaseModel):
    """A cited source document returned in a query response."""

    doc: str = Field(..., description="Source document name or URL")
    page: int | None = Field(default=None, description="Page number within the document")
    excerpt: str = Field(..., description="Relevant excerpt from the source")
    score: float | None = Field(default=None, description="Similarity score (0-1)")


class QueryResponse(BaseModel):
    """Outbound schema for POST /v1/query."""

    answer: str = Field(..., description="Grounded answer with citations")
    sources: list[SourceDocument] = Field(default_factory=list)
    model: str = Field(..., description="LLM model used")
    request_id: str = Field(..., description="Correlation ID for tracing")


class HealthResponse(BaseModel):
    """Outbound schema for GET /health."""

    status: str
    db: str
    model: str
