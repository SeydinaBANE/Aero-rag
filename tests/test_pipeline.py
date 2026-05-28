from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from langchain_core.documents import Document

from ingestion.pipeline import _deduplicate, _splitter


class TestTextSplitter:
    def test_splits_long_document(self) -> None:
        long_text = "Aviation regulation sentence. " * 100
        doc = Document(page_content=long_text, metadata={"source": "test"})
        chunks = _splitter.split_documents([doc])
        assert len(chunks) > 1
        for chunk in chunks:
            assert len(chunk.page_content) <= 512 + 64  # chunk_size + some tolerance

    def test_preserves_metadata(self) -> None:
        doc = Document(
            page_content="Short aviation text. " * 30,
            metadata={"source": "EASA Part-M", "page": 5},
        )
        chunks = _splitter.split_documents([doc])
        for chunk in chunks:
            assert chunk.metadata["source"] == "EASA Part-M"
            assert chunk.metadata["page"] == 5


class TestDeduplication:
    def test_filters_already_indexed_chunks(self) -> None:
        existing_doc = Document(
            page_content="Already indexed content",
            metadata={"content_hash": "abc123"},
        )
        new_doc = Document(
            page_content="Brand new content",
            metadata={"content_hash": "def456"},
        )

        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = [existing_doc]

        result = _deduplicate([existing_doc, new_doc], mock_vs)

        assert len(result) == 1
        assert result[0].metadata["content_hash"] == "def456"

    def test_returns_all_docs_on_empty_store(self) -> None:
        docs = [
            Document(page_content=f"Doc {i}", metadata={"content_hash": f"hash{i}"})
            for i in range(3)
        ]

        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = []

        result = _deduplicate(docs, mock_vs)
        assert len(result) == 3

    def test_handles_store_error_gracefully(self) -> None:
        docs = [Document(page_content="Test", metadata={"content_hash": "h1"})]
        mock_vs = MagicMock()
        mock_vs.similarity_search.side_effect = RuntimeError("DB error")

        result = _deduplicate(docs, mock_vs)
        assert len(result) == 1


class TestPipelineRun:
    def test_run_unknown_source_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown source"):
            from ingestion.pipeline import run

            run(["nonexistent_source"])

    def test_run_indexes_new_chunks(self) -> None:
        sample_doc = Document(
            page_content="EASA requires airworthiness. " * 20,
            metadata={"source": "EASA Part-M", "page": 1, "content_hash": "h1"},
        )

        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = []

        with (
            patch("ingestion.pipeline.PGVector", return_value=mock_vs),
            patch("ingestion.pipeline.build_embeddings", return_value=MagicMock()),
            patch("ingestion.loaders.easa.load", return_value=[sample_doc]),
        ):
            from ingestion.pipeline import run

            stats = run(["easa"])

        assert stats["easa"] > 0
        mock_vs.add_documents.assert_called_once()
