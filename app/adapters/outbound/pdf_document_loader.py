from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

import httpx
from langchain_community.document_loaders import PyPDFLoader

from app.domain.models import DocumentChunk, SourceUrl


class PdfUrlDocumentLoader:
    """Downloads PDFs from URLs and parses them into DocumentChunks."""

    def __init__(self, sources: list[SourceUrl]) -> None:
        self._sources = sources

    def load(self) -> list[DocumentChunk]:
        """Fetch and parse all configured source PDFs."""
        chunks: list[DocumentChunk] = []
        for source in self._sources:
            chunks.extend(self._fetch_and_parse(source))
        return chunks

    @staticmethod
    def _fetch_and_parse(source: SourceUrl) -> list[DocumentChunk]:
        """Download a single PDF, parse its pages, and clean up the temp file."""
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp_path = Path(tmp.name)
            with httpx.Client(timeout=60, follow_redirects=True) as client:
                response = client.get(source.url)
                response.raise_for_status()
                tmp_path.write_bytes(response.content)

        pages = PyPDFLoader(str(tmp_path)).load()
        tmp_path.unlink(missing_ok=True)

        return [
            DocumentChunk(
                content=page.page_content,
                source=source.name,
                content_hash=hashlib.sha256(page.page_content.encode()).hexdigest(),
                page=page.metadata.get("page"),
                url=source.url,
            )
            for page in pages
        ]
