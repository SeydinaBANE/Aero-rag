from __future__ import annotations

from typing import Protocol

from app.domain.models import DocumentChunk


class DocumentLoaderPort(Protocol):
    """Outbound port: loads raw document pages as DocumentChunks from an external source."""

    def load(self) -> list[DocumentChunk]: ...
