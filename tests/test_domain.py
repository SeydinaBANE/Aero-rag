from __future__ import annotations

from app.domain.exceptions import UnknownIngestionSourceError
from app.domain.models import Answer, DocumentChunk, HealthStatus, RetrievedChunk, SourceUrl
from app.domain.prompts import SYSTEM_PROMPT, format_citation_context


class TestDomainModels:
    def test_retrieved_chunk_defaults(self) -> None:
        chunk = RetrievedChunk(content="text", source="EASA Part-M")
        assert chunk.page is None
        assert chunk.score is None

    def test_answer_defaults_to_no_sources(self) -> None:
        answer = Answer(text="grounded answer")
        assert answer.sources == []

    def test_health_status_fields(self) -> None:
        status = HealthStatus(status="ok", db="ok")
        assert status.status == "ok"
        assert status.db == "ok"

    def test_document_chunk_fields(self) -> None:
        chunk = DocumentChunk(content="text", source="EASA Part-M", content_hash="abc123", page=3)
        assert chunk.page == 3
        assert chunk.url is None

    def test_source_url_fields(self) -> None:
        source = SourceUrl(name="EASA Part-M", url="https://example.com/part-m.pdf")
        assert source.name == "EASA Part-M"


class TestUnknownIngestionSourceError:
    def test_message_lists_available_sources(self) -> None:
        error = UnknownIngestionSourceError("bogus", ["easa", "faa"])
        assert "bogus" in str(error)
        assert "easa" in str(error)


class TestFormatCitationContext:
    def test_formats_source_and_page(self) -> None:
        chunks = [RetrievedChunk(content="Maintenance is required.", source="EASA Part-M", page=12)]
        formatted = format_citation_context(chunks)
        assert "[EASA Part-M, p.12]" in formatted
        assert "Maintenance is required." in formatted

    def test_unknown_page_renders_as_question_mark(self) -> None:
        chunks = [RetrievedChunk(content="text", source="FAA AC 43.13-1B")]
        formatted = format_citation_context(chunks)
        assert "p.?" in formatted

    def test_joins_multiple_chunks_with_blank_line(self) -> None:
        chunks = [
            RetrievedChunk(content="first", source="A", page=1),
            RetrievedChunk(content="second", source="B", page=2),
        ]
        formatted = format_citation_context(chunks)
        assert "first" in formatted
        assert "second" in formatted
        assert formatted.count("\n\n") == 1

    def test_empty_chunks_returns_empty_string(self) -> None:
        assert format_citation_context([]) == ""


class TestSystemPrompt:
    def test_mentions_citation_requirement(self) -> None:
        assert "cite" in SYSTEM_PROMPT.lower()

    def test_has_context_placeholder(self) -> None:
        assert "{context}" in SYSTEM_PROMPT
