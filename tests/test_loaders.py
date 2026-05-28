from __future__ import annotations

from unittest.mock import MagicMock, patch

from langchain_core.documents import Document


class TestEasaLoader:
    def test_load_returns_documents(self) -> None:
        mock_page = Document(
            page_content="EASA Part-M content",
            metadata={"source": "EASA Part-M", "page": 1},
        )

        with (
            patch("ingestion.loaders.easa.httpx.Client") as mock_client_cls,
            patch("ingestion.loaders.easa.PyPDFLoader") as mock_loader_cls,
        ):
            mock_response = MagicMock()
            mock_response.content = b"%PDF fake content"
            mock_response.raise_for_status = MagicMock()
            mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_response

            mock_loader = MagicMock()
            mock_loader.load.return_value = [mock_page]
            mock_loader_cls.return_value = mock_loader

            from ingestion.loaders import easa

            docs = easa.load(
                source_override=[{"name": "EASA Part-M", "url": "https://example.com/easa.pdf"}]
            )

        assert len(docs) == 1
        assert docs[0].metadata["source"] == "EASA Part-M"
        assert "content_hash" in docs[0].metadata

    def test_load_adds_content_hash(self) -> None:
        mock_page = Document(
            page_content="Unique EASA content for hashing",
            metadata={"page": 3},
        )

        with (
            patch("ingestion.loaders.easa.httpx.Client") as mock_client_cls,
            patch("ingestion.loaders.easa.PyPDFLoader") as mock_loader_cls,
        ):
            mock_response = MagicMock()
            mock_response.content = b"%PDF"
            mock_response.raise_for_status = MagicMock()
            mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_response

            mock_loader_cls.return_value.load.return_value = [mock_page]

            from ingestion.loaders import easa

            docs = easa.load(
                source_override=[{"name": "Test", "url": "https://example.com/test.pdf"}]
            )

        import hashlib

        expected_hash = hashlib.sha256(b"Unique EASA content for hashing").hexdigest()
        assert docs[0].metadata["content_hash"] == expected_hash

    def test_load_multiple_sources(self) -> None:
        mock_page = Document(page_content="content", metadata={"page": 1})

        with (
            patch("ingestion.loaders.easa.httpx.Client") as mock_client_cls,
            patch("ingestion.loaders.easa.PyPDFLoader") as mock_loader_cls,
        ):
            mock_response = MagicMock()
            mock_response.content = b"%PDF"
            mock_response.raise_for_status = MagicMock()
            mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_response
            mock_loader_cls.return_value.load.return_value = [mock_page]

            from ingestion.loaders import easa

            docs = easa.load(
                source_override=[
                    {"name": "Source A", "url": "https://example.com/a.pdf"},
                    {"name": "Source B", "url": "https://example.com/b.pdf"},
                ]
            )

        assert len(docs) == 2


class TestFaaLoader:
    def test_load_returns_documents(self) -> None:
        mock_page = Document(
            page_content="FAA AC content",
            metadata={"source": "FAA AC 43.13-1B", "page": 1},
        )

        with (
            patch("ingestion.loaders.faa.httpx.Client") as mock_client_cls,
            patch("ingestion.loaders.faa.PyPDFLoader") as mock_loader_cls,
        ):
            mock_response = MagicMock()
            mock_response.content = b"%PDF fake"
            mock_response.raise_for_status = MagicMock()
            mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_response

            mock_loader_cls.return_value.load.return_value = [mock_page]

            from ingestion.loaders import faa

            docs = faa.load(
                source_override=[{"name": "FAA AC 43.13-1B", "url": "https://example.com/faa.pdf"}]
            )

        assert len(docs) == 1
        assert docs[0].metadata["source"] == "FAA AC 43.13-1B"
        assert "content_hash" in docs[0].metadata
