from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from langchain_core.documents import Document

from app.adapters.outbound.langchain_vectorstore import (
    LangchainPgVectorStore,
    sync_connection_string,
)
from app.domain.models import DocumentChunk


class TestSyncConnectionString:
    def test_rewrites_asyncpg_to_psycopg(self) -> None:
        result = sync_connection_string("postgresql+asyncpg://user:pass@localhost:5432/db")
        assert result == "postgresql+psycopg://user:pass@localhost:5432/db"


class TestLangchainPgVectorStoreSearch:
    def test_search_maps_documents_to_retrieved_chunks(self) -> None:
        mock_vs = MagicMock()
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = [
            Document(
                page_content="Maintenance is required.",
                metadata={"source": "EASA Part-M", "page": 12, "score": 0.91},
            )
        ]
        mock_vs.as_retriever.return_value = mock_retriever

        store = LangchainPgVectorStore(vectorstore=mock_vs)
        results = store.search("What is required?", top_k=3, score_threshold=0.5)

        assert len(results) == 1
        assert results[0].source == "EASA Part-M"
        assert results[0].page == 12
        assert results[0].score == 0.91
        mock_vs.as_retriever.assert_called_once_with(
            search_type="similarity_score_threshold",
            search_kwargs={"k": 3, "score_threshold": 0.5},
        )


class TestLangchainPgVectorStoreAddChunks:
    def test_add_chunks_converts_to_documents(self) -> None:
        mock_vs = MagicMock()
        store = LangchainPgVectorStore(vectorstore=mock_vs)

        chunk = DocumentChunk(content="text", source="EASA Part-M", content_hash="abc123", page=1)
        store.add_chunks([chunk])

        mock_vs.add_documents.assert_called_once()
        (documents,), _ = mock_vs.add_documents.call_args
        assert documents[0].page_content == "text"
        assert documents[0].metadata["content_hash"] == "abc123"

    def test_add_chunks_skips_empty_list(self) -> None:
        mock_vs = MagicMock()
        store = LangchainPgVectorStore(vectorstore=mock_vs)

        store.add_chunks([])

        mock_vs.add_documents.assert_not_called()


class TestLangchainPgVectorStoreExistingContentHashes:
    def test_returns_hashes_from_store(self) -> None:
        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = [
            Document(page_content="x", metadata={"content_hash": "abc123"}),
            Document(page_content="y", metadata={}),
        ]
        store = LangchainPgVectorStore(vectorstore=mock_vs)

        assert store.existing_content_hashes() == {"abc123"}

    def test_propagates_store_errors(self) -> None:
        mock_vs = MagicMock()
        mock_vs.similarity_search.side_effect = RuntimeError("DB error")
        store = LangchainPgVectorStore(vectorstore=mock_vs)

        with pytest.raises(RuntimeError):
            store.existing_content_hashes()


class TestLangchainPgVectorStorePing:
    def test_ping_returns_true_on_success(self) -> None:
        mock_vs = MagicMock()
        store = LangchainPgVectorStore(vectorstore=mock_vs)

        assert store.ping() is True

    def test_ping_propagates_errors(self) -> None:
        mock_vs = MagicMock()
        mock_vs.similarity_search.side_effect = RuntimeError("DB unreachable")
        store = LangchainPgVectorStore(vectorstore=mock_vs)

        with pytest.raises(RuntimeError):
            store.ping()
