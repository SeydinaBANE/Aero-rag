from __future__ import annotations

from langchain_core.vectorstores import VectorStoreRetriever
from langchain_postgres import PGVector

from app.config import settings


def build_retriever(vectorstore: PGVector) -> VectorStoreRetriever:
    return vectorstore.as_retriever(
        search_type="similarity_score_threshold",
        search_kwargs={
            "k": settings.retriever_top_k,
            "score_threshold": settings.retriever_score_threshold,
        },
    )
