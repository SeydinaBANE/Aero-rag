from __future__ import annotations

from typing import Any

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain_postgres import PGVector

from app.config import settings
from app.rag.prompts import RAG_PROMPT
from app.rag.retriever import build_retriever


def _sync_connection_string() -> str:
    url = settings.database_url.removeprefix("postgresql+asyncpg://")
    return f"postgresql+psycopg://{url}"


def _format_docs(docs: list[Document]) -> str:
    return "\n\n".join(
        f"[{doc.metadata.get('source', 'unknown')}, "
        f"p.{doc.metadata.get('page', '?')}]\n{doc.page_content}"
        for doc in docs
    )


def _prepare_prompt_input(x: dict[str, Any]) -> dict[str, Any]:
    return {"context": _format_docs(x["context"]), "input": x["input"]}


def _extract_context(x: dict[str, Any]) -> list[Document]:
    return x["context"]  # type: ignore[no-any-return]


def build_vectorstore() -> PGVector:
    embeddings = HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    return PGVector(
        embeddings=embeddings,
        collection_name="aviation_docs",
        connection=_sync_connection_string(),
        use_jsonb=True,
    )


def build_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.openrouter_model,
        openai_api_base=settings.openrouter_base_url,
        openai_api_key=settings.openrouter_api_key,
        default_headers={
            "HTTP-Referer": settings.openrouter_site_url,
            "X-Title": "AeroRAG",
        },
        temperature=0.0,
    )


def build_chain(vectorstore: PGVector | None = None) -> Any:
    vs = vectorstore or build_vectorstore()
    llm = build_llm()
    retriever = build_retriever(vs)

    retrieve = RunnableParallel(
        context=retriever,
        input=RunnablePassthrough(),
    )

    answer_chain = RunnableLambda(_prepare_prompt_input) | RAG_PROMPT | llm | StrOutputParser()

    return retrieve | RunnableParallel(
        answer=answer_chain,
        context=RunnableLambda(_extract_context),
    )
