from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.domain.exceptions import UnknownIngestionSourceError


class TestPipelineRun:
    def test_run_unknown_source_raises(self) -> None:
        from ingestion.pipeline import run

        with pytest.raises(UnknownIngestionSourceError):
            run(["nonexistent_source"])

    def test_run_validates_all_sources_before_ingesting(self) -> None:
        from ingestion.pipeline import run

        with pytest.raises(UnknownIngestionSourceError):
            run(["easa", "nonexistent"])

    @patch("ingestion.pipeline.LangchainPgVectorStore")
    @patch("ingestion.pipeline.LangChainRecursiveChunker")
    @patch("ingestion.pipeline.IngestionService")
    def test_run_creates_service_with_adapters(
        self,
        mock_service_cls: MagicMock,
        mock_chunker_cls: MagicMock,
        mock_vs_cls: MagicMock,
    ) -> None:
        from ingestion.pipeline import run

        mock_service = MagicMock()
        mock_service.run.return_value = {"easa": 3}
        mock_service_cls.return_value = mock_service

        stats = run(["easa"])

        mock_service_cls.assert_called_once()
        mock_service.run.assert_called_once_with(["easa"])
        assert stats == {"easa": 3}

    @patch("ingestion.pipeline.LangchainPgVectorStore")
    @patch("ingestion.pipeline.LangChainRecursiveChunker")
    @patch("ingestion.pipeline.IngestionService")
    def test_run_all_passes_all_source_names(
        self,
        mock_service_cls: MagicMock,
        mock_chunker_cls: MagicMock,
        mock_vs_cls: MagicMock,
    ) -> None:
        from ingestion.pipeline import SOURCES, run

        mock_service = MagicMock()
        mock_service.run.return_value = dict.fromkeys(SOURCES, 0)
        mock_service_cls.return_value = mock_service

        stats = run(list(SOURCES.keys()))

        mock_service.run.assert_called_once_with(list(SOURCES.keys()))
        assert len(stats) == len(SOURCES)
