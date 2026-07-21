from __future__ import annotations

from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_postgres import PGVector
from sqlalchemy import Engine, create_engine

from app.config import settings
from app.domain.models import DocumentChunk, RetrievedChunk

COLLECTION_NAME = "aviation_docs"


def sync_connection_string(database_url: str) -> str:
    url = database_url.removeprefix("postgresql+asyncpg://")
    return f"postgresql+psycopg://{url}"


def _build_engine() -> Engine:
    return create_engine(
        sync_connection_string(settings.database_url),
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_recycle=3600,
        pool_pre_ping=True,
    )


class LangchainPgVectorStore:
    def __init__(self, vectorstore: PGVector | None = None) -> None:
        self._vectorstore = vectorstore or self._build_vectorstore()

    @staticmethod
    def _build_vectorstore() -> PGVector:
        embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        return PGVector(
            embeddings=embeddings,
            collection_name=COLLECTION_NAME,
            connection=_build_engine(),
            use_jsonb=True,
        )

    def search(self, query: str, *, top_k: int, score_threshold: float) -> list[RetrievedChunk]:
        retriever = self._vectorstore.as_retriever(
            search_type="similarity_score_threshold",
            search_kwargs={"k": top_k, "score_threshold": score_threshold},
        )
        docs = retriever.invoke(query)
        return [self._to_retrieved_chunk(doc) for doc in docs]

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        if not chunks:
            return
        self._vectorstore.add_documents([self._to_document(chunk) for chunk in chunks])

    def existing_content_hashes(self) -> set[str]:
        results = self._vectorstore.similarity_search("", k=10000, filter={})
        return {
            doc.metadata.get("content_hash", "")
            for doc in results
            if doc.metadata.get("content_hash")
        }

    def ping(self) -> bool:
        self._vectorstore.similarity_search("ping", k=1)
        return True

    @staticmethod
    def _to_retrieved_chunk(doc: Document) -> RetrievedChunk:
        return RetrievedChunk(
            content=doc.page_content,
            source=doc.metadata.get("source", "unknown"),
            page=doc.metadata.get("page"),
            score=doc.metadata.get("score"),
        )

    @staticmethod
    def _to_document(chunk: DocumentChunk) -> Document:
        metadata: dict[str, str | int] = {
            "source": chunk.source,
            "content_hash": chunk.content_hash,
        }
        if chunk.page is not None:
            metadata["page"] = chunk.page
        if chunk.url is not None:
            metadata["url"] = chunk.url
        return Document(page_content=chunk.content, metadata=metadata)
