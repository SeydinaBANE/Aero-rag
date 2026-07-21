from __future__ import annotations

from typing import Protocol

from app.domain.models import DocumentChunk


class DocumentLoaderPort(Protocol):
    def load(self) -> list[DocumentChunk]: ...
