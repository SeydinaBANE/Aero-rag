from __future__ import annotations

from app.adapters.outbound.langchain_chunker import LangChainRecursiveChunker
from app.domain.models import DocumentChunk


class TestLangChainRecursiveChunker:
    def test_splits_long_document(self) -> None:
        chunker = LangChainRecursiveChunker()
        long_text = "Aviation regulation sentence. " * 100
        chunk = DocumentChunk(content=long_text, source="test", content_hash="h1")

        result = chunker.split([chunk])

        assert len(result) > 1
        for piece in result:
            assert len(piece.content) <= 512 + 64

    def test_preserves_metadata(self) -> None:
        chunker = LangChainRecursiveChunker()
        chunk = DocumentChunk(
            content="Short aviation text. " * 30,
            source="EASA Part-M",
            content_hash="h1",
            page=5,
        )

        result = chunker.split([chunk])

        for piece in result:
            assert piece.source == "EASA Part-M"
            assert piece.page == 5
            assert piece.content_hash == "h1"
