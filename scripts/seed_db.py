"""Seed the local pgvector DB with minimal sample documents for development."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from langchain_core.documents import Document
from langchain_postgres import PGVector

from ingestion.pipeline import COLLECTION_NAME, _sync_connection_string, build_embeddings

SAMPLE_DOCS = [
    Document(
        page_content=(
            "EASA Part-M Section A, Subpart C — Continuing Airworthiness. "
            "The owner or operator of an aircraft is responsible for maintaining "
            "the aircraft in an airworthy condition. Maintenance must be performed "
            "by an approved maintenance organisation in accordance with Part-145."
        ),
        metadata={"source": "EASA Part-M", "page": 12, "content_hash": "seed-easa-001"},
    ),
    Document(
        page_content=(
            "FAA AC 43.13-1B Chapter 1 — Airframe and Powerplant Inspection. "
            "Inspections shall be conducted at intervals specified in the aircraft "
            "maintenance manual. All defects found must be corrected before return "
            "to service unless a deferral is permitted under the MEL."
        ),
        metadata={"source": "FAA AC 43.13-1B", "page": 1, "content_hash": "seed-faa-001"},
    ),
    Document(
        page_content=(
            "ICAO Annex 6 — Operation of Aircraft Part I Section 6.2. "
            "An operator shall not operate an aircraft unless a maintenance programme "
            "for that aircraft has been approved by the State of Registry. "
            "The programme shall include tasks and intervals recommended by the manufacturer."
        ),
        metadata={"source": "ICAO Annex 6", "page": 42, "content_hash": "seed-icao-001"},
    ),
]


def seed() -> None:
    embeddings = build_embeddings()
    vectorstore = PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=_sync_connection_string(),
        use_jsonb=True,
    )
    vectorstore.add_documents(SAMPLE_DOCS)
    print(f"Seeded {len(SAMPLE_DOCS)} sample documents into '{COLLECTION_NAME}'")


if __name__ == "__main__":
    seed()
