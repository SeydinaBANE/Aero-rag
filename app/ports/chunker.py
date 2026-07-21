from __future__ import annotations

from typing import Protocol

from app.domain.models import DocumentChunk


class ChunkerPort(Protocol):
    """Outbound port: splits document chunks into smaller overlapping segments."""

    def split(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]: ...
