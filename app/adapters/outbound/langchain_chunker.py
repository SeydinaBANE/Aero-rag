from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.domain.models import DocumentChunk


class LangChainRecursiveChunker:
    """Splits document chunks into smaller overlapping segments via LangChain TextSplitter."""

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 64) -> None:
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ".", " "],
        )

    def split(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]:
        """Split each chunk into smaller segments and return them as DocumentChunks."""
        documents = [self._to_document(chunk) for chunk in chunks]
        return [self._to_chunk(doc) for doc in self._splitter.split_documents(documents)]

    @staticmethod
    def _to_document(chunk: DocumentChunk) -> Document:
        """Convert a domain DocumentChunk to a LangChain Document for splitting."""
        metadata: dict[str, str | int] = {
            "source": chunk.source,
            "content_hash": chunk.content_hash,
        }
        if chunk.page is not None:
            metadata["page"] = chunk.page
        if chunk.url is not None:
            metadata["url"] = chunk.url
        return Document(page_content=chunk.content, metadata=metadata)

    @staticmethod
    def _to_chunk(doc: Document) -> DocumentChunk:
        """Convert a LangChain Document back to a domain DocumentChunk."""
        return DocumentChunk(
            content=doc.page_content,
            source=doc.metadata.get("source", "unknown"),
            content_hash=doc.metadata.get("content_hash", ""),
            page=doc.metadata.get("page"),
            url=doc.metadata.get("url"),
        )
