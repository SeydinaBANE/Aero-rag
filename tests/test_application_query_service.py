from __future__ import annotations

import pytest

from app.application.query_service import RagQueryService
from app.domain.exceptions import LLMGenerationError
from app.domain.models import DocumentChunk, HealthStatus, RetrievedChunk


class FakeVectorStore:
    def __init__(
        self,
        chunks: list[RetrievedChunk] | None = None,
        ping_error: Exception | None = None,
    ) -> None:
        self._chunks = chunks or []
        self._ping_error = ping_error
        self.last_search_kwargs: dict[str, object] = {}

    def search(self, query: str, *, top_k: int, score_threshold: float) -> list[RetrievedChunk]:
        self.last_search_kwargs = {
            "query": query,
            "top_k": top_k,
            "score_threshold": score_threshold,
        }
        return self._chunks

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        raise NotImplementedError

    def existing_content_hashes(self) -> set[str]:
        raise NotImplementedError

    def ping(self) -> bool:
        if self._ping_error:
            raise self._ping_error
        return True


class FakeChatModel:
    def __init__(self, response: str = "answer", error: Exception | None = None) -> None:
        self._response = response
        self._error = error
        self.last_call: dict[str, str] = {}

    def generate(self, *, system_prompt: str, question: str) -> str:
        self.last_call = {"system_prompt": system_prompt, "question": question}
        if self._error:
            raise self._error
        return self._response


class TestRagQueryServiceAnswer:
    def test_answer_returns_grounded_text_and_sources(self) -> None:
        chunk = RetrievedChunk(
            content="Maintenance is required.", source="EASA Part-M", page=12, score=0.9
        )
        vector_store = FakeVectorStore(chunks=[chunk])
        chat_model = FakeChatModel(response="Per EASA Part-M p.12, maintenance is required.")
        service = RagQueryService(vector_store, chat_model, score_threshold=0.5)

        answer = service.answer("What is required?", top_k=3)

        assert answer.text == "Per EASA Part-M p.12, maintenance is required."
        assert answer.sources == [chunk]

    def test_answer_passes_top_k_and_score_threshold_to_search(self) -> None:
        vector_store = FakeVectorStore()
        service = RagQueryService(vector_store, FakeChatModel(), score_threshold=0.7)

        service.answer("question", top_k=8)

        assert vector_store.last_search_kwargs == {
            "query": "question",
            "top_k": 8,
            "score_threshold": 0.7,
        }

    def test_answer_includes_citation_context_in_system_prompt(self) -> None:
        chunk = RetrievedChunk(content="Maintenance is required.", source="EASA Part-M", page=12)
        vector_store = FakeVectorStore(chunks=[chunk])
        chat_model = FakeChatModel()
        service = RagQueryService(vector_store, chat_model, score_threshold=0.5)

        service.answer("question", top_k=3)

        assert "[EASA Part-M, p.12]" in chat_model.last_call["system_prompt"]
        assert chat_model.last_call["question"] == "question"

    def test_answer_wraps_chat_model_errors(self) -> None:
        vector_store = FakeVectorStore()
        chat_model = FakeChatModel(error=RuntimeError("OpenRouter timeout"))
        service = RagQueryService(vector_store, chat_model, score_threshold=0.5)

        with pytest.raises(LLMGenerationError):
            service.answer("question", top_k=3)


class TestRagQueryServiceCheckHealth:
    def test_returns_ok_when_ping_succeeds(self) -> None:
        service = RagQueryService(FakeVectorStore(), FakeChatModel(), score_threshold=0.5)
        assert service.check_health() == HealthStatus(status="ok", db="ok")

    def test_returns_degraded_when_ping_fails(self) -> None:
        vector_store = FakeVectorStore(ping_error=RuntimeError("DB unreachable"))
        service = RagQueryService(vector_store, FakeChatModel(), score_threshold=0.5)
        assert service.check_health() == HealthStatus(status="degraded", db="degraded")
