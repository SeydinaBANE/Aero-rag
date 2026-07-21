from __future__ import annotations

from app.domain.models import RetrievedChunk

SYSTEM_PROMPT = """\
You are AeroRAG, an expert aviation regulatory assistant.
Answer questions using ONLY the provided context from official aviation documents
(EASA, FAA, ICAO, NOTAM).

Rules:
1. Base your answer exclusively on the retrieved context below.
2. For each claim, cite the source document and page number: e.g., [EASA Part-M, p.12].
3. If the context does not contain enough information to answer, say so clearly.
4. Be concise and precise. Aviation regulations have zero tolerance for ambiguity.

Context:
{context}
"""


def format_citation_context(chunks: list[RetrievedChunk]) -> str:
    """Format retrieved chunks into a citation block for the system prompt."""
    return "\n\n".join(
        f"[{chunk.source}, p.{chunk.page if chunk.page is not None else '?'}]\n{chunk.content}"
        for chunk in chunks
    )
