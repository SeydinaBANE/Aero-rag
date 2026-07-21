from __future__ import annotations

import pytest

from app.application.ingestion_service import IngestionService
from app.domain.exceptions import UnknownIngestionSourceError
from app.domain.models import DocumentChunk, RetrievedChunk


class FakeLoader:
    def __init__(self, chunks: list[DocumentChunk]) -> None:
        self._chunks = chunks

    def load(self) -> list[DocumentChunk]:
        return self._chunks


class FakeChunker:
    def split(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]:
        return chunks


class FakeVectorStore:
    def __init__(
        self,
        existing_hashes: set[str] | None = None,
        existing_hashes_error: Exception | None = None,
    ) -> None:
        self._existing_hashes = existing_hashes or set()
        self._existing_hashes_error = existing_hashes_error
        self.added_chunks: list[DocumentChunk] = []

    def search(self, query: str, *, top_k: int, score_threshold: float) -> list[RetrievedChunk]:
        raise NotImplementedError

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        self.added_chunks.extend(chunks)

    def existing_content_hashes(self) -> set[str]:
        if self._existing_hashes_error:
            raise self._existing_hashes_error
        return self._existing_hashes

    def ping(self) -> bool:
        raise NotImplementedError


class TestIngestionServiceRun:
    def test_run_unknown_source_raises(self) -> None:
        service = IngestionService(FakeVectorStore(), FakeChunker(), {})
        with pytest.raises(UnknownIngestionSourceError):
            service.run(["nonexistent"])

    def test_run_indexes_new_chunks(self) -> None:
        chunk = DocumentChunk(
            content="EASA requires airworthiness.", source="EASA Part-M", content_hash="h1"
        )
        vector_store = FakeVectorStore()
        service = IngestionService(vector_store, FakeChunker(), {"easa": FakeLoader([chunk])})

        stats = service.run(["easa"])

        assert stats == {"easa": 1}
        assert vector_store.added_chunks == [chunk]

    def test_run_skips_already_indexed_chunks(self) -> None:
        chunk = DocumentChunk(content="text", source="EASA Part-M", content_hash="h1")
        vector_store = FakeVectorStore(existing_hashes={"h1"})
        service = IngestionService(vector_store, FakeChunker(), {"easa": FakeLoader([chunk])})

        stats = service.run(["easa"])

        assert stats == {"easa": 0}
        assert vector_store.added_chunks == []

    def test_run_treats_store_as_empty_on_hash_fetch_error(self) -> None:
        chunk = DocumentChunk(content="text", source="EASA Part-M", content_hash="h1")
        vector_store = FakeVectorStore(existing_hashes_error=RuntimeError("DB error"))
        service = IngestionService(vector_store, FakeChunker(), {"easa": FakeLoader([chunk])})

        stats = service.run(["easa"])

        assert stats == {"easa": 1}

    def test_run_validates_all_names_before_ingesting(self) -> None:
        chunk = DocumentChunk(content="text", source="EASA Part-M", content_hash="h1")
        vector_store = FakeVectorStore()
        service = IngestionService(vector_store, FakeChunker(), {"easa": FakeLoader([chunk])})

        with pytest.raises(UnknownIngestionSourceError):
            service.run(["easa", "bogus"])

        assert vector_store.added_chunks == []
