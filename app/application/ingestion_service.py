from __future__ import annotations

import logging

from app.domain.exceptions import UnknownIngestionSourceError
from app.domain.models import DocumentChunk
from app.ports.chunker import ChunkerPort
from app.ports.document_loader import DocumentLoaderPort
from app.ports.vector_store import VectorStorePort

logger = logging.getLogger(__name__)


class IngestionService:
    """Application service: loads, chunks, deduplicates, and stores document chunks."""

    def __init__(
        self,
        vector_store: VectorStorePort,
        chunker: ChunkerPort,
        loaders: dict[str, DocumentLoaderPort],
    ) -> None:
        self._vector_store = vector_store
        self._chunker = chunker
        self._loaders = loaders

    def run(self, source_names: list[str]) -> dict[str, int]:
        """Ingest one or more named sources. Returns {source_name: new_chunk_count}."""
        for name in source_names:
            if name not in self._loaders:
                raise UnknownIngestionSourceError(name, list(self._loaders))

        return {name: self._ingest_source(name) for name in source_names}

    def _ingest_source(self, name: str) -> int:
        """Load, chunk, deduplicate, and store all pages for a single source."""
        logger.info("Loading source: %s", name)
        raw_chunks = self._loaders[name].load()
        chunks = self._chunker.split(raw_chunks)
        new_chunks = self._deduplicate(chunks)

        if new_chunks:
            self._vector_store.add_chunks(new_chunks)
            logger.info("Indexed %d new chunks for '%s'", len(new_chunks), name)
        else:
            logger.info("No new chunks for '%s'", name)

        return len(new_chunks)

    def _deduplicate(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]:
        """Filter out chunks whose content_hash already exists in the vector store."""
        try:
            existing_hashes = self._vector_store.existing_content_hashes()
        except Exception:
            logger.debug("Could not fetch existing hashes; treating store as empty")
            existing_hashes = set()

        new_chunks = [chunk for chunk in chunks if chunk.content_hash not in existing_hashes]
        logger.info(
            "dedup: %d total, %d already indexed, %d new",
            len(chunks),
            len(chunks) - len(new_chunks),
            len(new_chunks),
        )
        return new_chunks
