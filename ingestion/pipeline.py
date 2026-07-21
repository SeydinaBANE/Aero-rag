"""Chunk -> embed -> upsert pipeline for AeroRAG.

Run directly:
    python -m ingestion.pipeline --source easa
    python -m ingestion.pipeline --source faa
    python -m ingestion.pipeline --source all
"""

from __future__ import annotations

import argparse
import logging

from app.adapters.outbound.langchain_chunker import LangChainRecursiveChunker
from app.adapters.outbound.langchain_vectorstore import LangchainPgVectorStore
from app.adapters.outbound.pdf_document_loader import PdfUrlDocumentLoader
from app.application.ingestion_service import IngestionService
from app.domain.exceptions import UnknownIngestionSourceError
from app.ports.document_loader import DocumentLoaderPort
from ingestion.sources.easa import EASA_SOURCES
from ingestion.sources.faa import FAA_SOURCES

logger = logging.getLogger(__name__)

SOURCES: dict[str, DocumentLoaderPort] = {
    "easa": PdfUrlDocumentLoader(EASA_SOURCES),
    "faa": PdfUrlDocumentLoader(FAA_SOURCES),
}


def run(source_names: list[str]) -> dict[str, int]:
    """Wire adapters and run the ingestion pipeline for the given source names."""
    for name in source_names:
        if name not in SOURCES:
            raise UnknownIngestionSourceError(name, list(SOURCES))

    service = IngestionService(
        vector_store=LangchainPgVectorStore(),
        chunker=LangChainRecursiveChunker(),
        loaders=SOURCES,
    )
    return service.run(source_names)


def main() -> None:
    """CLI entry point: parse args and run the ingestion pipeline."""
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
