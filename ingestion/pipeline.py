"""Chunk -> embed -> upsert pipeline for AeroRAG.

Run directly:
    python -m ingestion.pipeline --source easa
    python -m ingestion.pipeline --source faa
    python -m ingestion.pipeline --source all
"""

from __future__ import annotations

import argparse
import logging
from typing import Any

from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings
from ingestion.loaders import easa, faa

logger = logging.getLogger(__name__)

SOURCES: dict[str, Any] = {
    "easa": easa,
    "faa": faa,
}

COLLECTION_NAME = "aviation_docs"

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,
    chunk_overlap=64,
    separators=["\n\n", "\n", ".", " "],
)


def _sync_connection_string() -> str:
    url = settings.database_url.removeprefix("postgresql+asyncpg://")
    return f"postgresql+psycopg://{url}"


def build_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def _deduplicate(docs: list[Document], vectorstore: PGVector) -> list[Document]:
    """Filter out chunks whose content_hash already exists in the store."""
    existing_hashes: set[str] = set()
    try:
        results = vectorstore.similarity_search("", k=10000, filter={})
        existing_hashes = {
            doc.metadata.get("content_hash", "")
            for doc in results
            if doc.metadata.get("content_hash")
        }
    except Exception:
        logger.debug("Could not fetch existing hashes; treating store as empty")

    new_docs = [doc for doc in docs if doc.metadata.get("content_hash") not in existing_hashes]
    logger.info(
        "dedup: %d total, %d already indexed, %d new",
        len(docs),
        len(docs) - len(new_docs),
        len(new_docs),
    )
    return new_docs


def run(source_names: list[str]) -> dict[str, int]:
    for name in source_names:
        if name not in SOURCES:
            raise ValueError(f"Unknown source: {name}. Available: {list(SOURCES)}")

    embeddings = build_embeddings()
    vectorstore = PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=_sync_connection_string(),
        use_jsonb=True,
    )

    stats: dict[str, int] = {}

    for name in source_names:
        loader = SOURCES[name]
        logger.info("Loading source: %s", name)
        raw_docs = loader.load()

        chunks = _splitter.split_documents(raw_docs)
        new_chunks = _deduplicate(chunks, vectorstore)

        if new_chunks:
            vectorstore.add_documents(new_chunks)
            logger.info("Indexed %d new chunks for '%s'", len(new_chunks), name)
        else:
            logger.info("No new chunks for '%s'", name)

        stats[name] = len(new_chunks)

    return stats


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="AeroRAG ingestion pipeline")
    parser.add_argument(
        "--source",
        choices=[*list(SOURCES.keys()), "all"],
        default="all",
        help="Document source to ingest",
    )
    args = parser.parse_args()

    source_names = list(SOURCES.keys()) if args.source == "all" else [args.source]
    stats = run(source_names)
    for src, count in stats.items():
        print(f"{src}: {count} new chunks indexed")


if __name__ == "__main__":
    main()
