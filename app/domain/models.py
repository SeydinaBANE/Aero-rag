from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class SourceUrl:
    """A named URL pointing to a source document to be ingested."""

    name: str
    url: str


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    """A vector-store search result with content, source metadata, and similarity score."""

    content: str
    source: str
    page: int | None = None
    score: float | None = None


@dataclass(frozen=True, slots=True)
class Answer:
    """A grounded LLM answer with the source chunks that supported it."""

    text: str
    sources: list[RetrievedChunk] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class HealthStatus:
    """Health check result for the API and database connectivity."""

    status: str
    db: str


@dataclass(frozen=True, slots=True)
class DocumentChunk:
    """A chunk of text from a source document, ready for embedding and storage."""

    content: str
    source: str
    content_hash: str
    page: int | None = None
    url: str | None = None
