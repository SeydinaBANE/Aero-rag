from __future__ import annotations

from app.domain.exceptions import LLMGenerationError
from app.domain.models import Answer, HealthStatus
from app.domain.prompts import SYSTEM_PROMPT, format_citation_context
from app.ports.chat_model import ChatModelPort
from app.ports.vector_store import VectorStorePort


class RagQueryService:
    """Application service: orchestrates vector-store retrieval and LLM generation."""

    def __init__(
        self,
        vector_store: VectorStorePort,
        chat_model: ChatModelPort,
        *,
        score_threshold: float,
    ) -> None:
        self._vector_store = vector_store
        self._chat_model = chat_model
        self._score_threshold = score_threshold

    def answer(self, question: str, *, top_k: int) -> Answer:
        """Retrieve relevant chunks and generate a cited answer."""
        chunks = self._vector_store.search(
            question, top_k=top_k, score_threshold=self._score_threshold
        )
        system_prompt = SYSTEM_PROMPT.format(context=format_citation_context(chunks))

        try:
            text = self._chat_model.generate(system_prompt=system_prompt, question=question)
        except Exception as exc:
            raise LLMGenerationError(str(exc)) from exc

        return Answer(text=text, sources=chunks)

    def check_health(self) -> HealthStatus:
        """Ping the vector store and return degraded/ok status."""
        try:
            self._vector_store.ping()
        except Exception:
            return HealthStatus(status="degraded", db="degraded")
        return HealthStatus(status="ok", db="ok")
