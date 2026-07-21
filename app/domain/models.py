from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class SourceUrl:
    name: str
    url: str


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    content: str
    source: str
    page: int | None = None
    score: float | None = None


@dataclass(frozen=True, slots=True)
class Answer:
    text: str
    sources: list[RetrievedChunk] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class HealthStatus:
    status: str
    db: str


@dataclass(frozen=True, slots=True)
class DocumentChunk:
    content: str
    source: str
    content_hash: str
    page: int | None = None
    url: str | None = None
