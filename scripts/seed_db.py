"""Seed the local pgvector DB with minimal sample documents for development."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.adapters.outbound.langchain_vectorstore import (
    COLLECTION_NAME,
    LangchainPgVectorStore,
)
from app.domain.models import DocumentChunk

SAMPLE_CHUNKS = [
    DocumentChunk(
        content=(
            "EASA Part-M Section A, Subpart C — Continuing Airworthiness. "
            "The owner or operator of an aircraft is responsible for maintaining "
            "the aircraft in an airworthy condition. Maintenance must be performed "
            "by an approved maintenance organisation in accordance with Part-145."
        ),
        source="EASA Part-M",
        content_hash="seed-easa-001",
        page=12,
    ),
    DocumentChunk(
        content=(
            "FAA AC 43.13-1B Chapter 1 — Airframe and Powerplant Inspection. "
            "Inspections shall be conducted at intervals specified in the aircraft "
            "maintenance manual. All defects found must be corrected before return "
            "to service unless a deferral is permitted under the MEL."
        ),
        source="FAA AC 43.13-1B",
        content_hash="seed-faa-001",
        page=1,
    ),
    DocumentChunk(
        content=(
            "ICAO Annex 6 — Operation of Aircraft Part I Section 6.2. "
            "An operator shall not operate an aircraft unless a maintenance programme "
            "for that aircraft has been approved by the State of Registry. "
            "The programme shall include tasks and intervals recommended by the manufacturer."
        ),
        source="ICAO Annex 6",
        content_hash="seed-icao-001",
        page=42,
    ),
]


def seed() -> None:
    store = LangchainPgVectorStore()
    store.add_chunks(SAMPLE_CHUNKS)
    print(f"Seeded {len(SAMPLE_CHUNKS)} sample documents into '{COLLECTION_NAME}'")


if __name__ == "__main__":
    seed()
