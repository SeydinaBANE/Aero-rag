from __future__ import annotations

import hashlib
from unittest.mock import MagicMock, patch

from langchain_core.documents import Document

from app.adapters.outbound.pdf_document_loader import PdfUrlDocumentLoader
from app.domain.models import SourceUrl


class TestPdfUrlDocumentLoader:
    def test_load_returns_document_chunks(self) -> None:
        mock_page = Document(page_content="EASA Part-M content", metadata={"page": 1})

        with (
            patch("app.adapters.outbound.pdf_document_loader.httpx.Client") as mock_client_cls,
            patch("app.adapters.outbound.pdf_document_loader.PyPDFLoader") as mock_loader_cls,
        ):
            mock_response = MagicMock()
            mock_response.content = b"%PDF fake content"
            mock_response.raise_for_status = MagicMock()
            mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_response
            mock_loader_cls.return_value.load.return_value = [mock_page]

            loader = PdfUrlDocumentLoader(
                [SourceUrl(name="EASA Part-M", url="https://example.com/easa.pdf")]
            )
            chunks = loader.load()

        assert len(chunks) == 1
        assert chunks[0].source == "EASA Part-M"
        assert chunks[0].url == "https://example.com/easa.pdf"
        assert chunks[0].page == 1

    def test_load_computes_content_hash(self) -> None:
        mock_page = Document(page_content="Unique content for hashing", metadata={"page": 3})

        with (
            patch("app.adapters.outbound.pdf_document_loader.httpx.Client") as mock_client_cls,
            patch("app.adapters.outbound.pdf_document_loader.PyPDFLoader") as mock_loader_cls,
        ):
            mock_response = MagicMock()
            mock_response.content = b"%PDF"
            mock_response.raise_for_status = MagicMock()
            mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_response
            mock_loader_cls.return_value.load.return_value = [mock_page]

            loader = PdfUrlDocumentLoader([SourceUrl(name="Test", url="https://example.com/t.pdf")])
            chunks = loader.load()

        expected_hash = hashlib.sha256(b"Unique content for hashing").hexdigest()
        assert chunks[0].content_hash == expected_hash

    def test_load_multiple_sources(self) -> None:
        mock_page = Document(page_content="content", metadata={"page": 1})

        with (
            patch("app.adapters.outbound.pdf_document_loader.httpx.Client") as mock_client_cls,
            patch("app.adapters.outbound.pdf_document_loader.PyPDFLoader") as mock_loader_cls,
        ):
            mock_response = MagicMock()
            mock_response.content = b"%PDF"
            mock_response.raise_for_status = MagicMock()
            mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_response
            mock_loader_cls.return_value.load.return_value = [mock_page]

            loader = PdfUrlDocumentLoader(
                [
                    SourceUrl(name="Source A", url="https://example.com/a.pdf"),
                    SourceUrl(name="Source B", url="https://example.com/b.pdf"),
                ]
            )
            chunks = loader.load()

        assert len(chunks) == 2
        assert {c.source for c in chunks} == {"Source A", "Source B"}
