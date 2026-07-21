from __future__ import annotations

from typing import Protocol

from app.domain.models import DocumentChunk, RetrievedChunk


class VectorStorePort(Protocol):
    """Outbound port: vector similarity search, chunk storage, and store health checks."""

    def search(self, query: str, *, top_k: int, score_threshold: float) -> list[RetrievedChunk]: ...

    def add_chunks(self, chunks: list[DocumentChunk]) -> None: ...

    def existing_content_hashes(self) -> set[str]: ...

    def ping(self) -> bool: ...
