from __future__ import annotations

from langchain_openai import ChatOpenAI
from openai import APIConnectionError, APITimeoutError, RateLimitError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings


class OpenRouterChatModel:
    """OpenRouter LLM adapter implementing ChatModelPort with automatic retries."""

    def __init__(self, llm: ChatOpenAI | None = None) -> None:
        self._llm = llm or self._build_llm()

    @staticmethod
    def _build_llm() -> ChatOpenAI:
        """Construct a ChatOpenAI client pointed at the OpenRouter API."""
        return ChatOpenAI(
            model=settings.openrouter_model,
            openai_api_base=settings.openrouter_base_url,
            openai_api_key=settings.openrouter_api_key,
            default_headers={
                "HTTP-Referer": settings.openrouter_site_url,
                "X-Title": "AeroRAG",
            },
            temperature=0.0,
            timeout=settings.llm_timeout,
        )

    @retry(
        retry=retry_if_exception_type((RateLimitError, APIConnectionError, APITimeoutError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=30),
        reraise=True,
    )
    def generate(self, *, system_prompt: str, question: str) -> str:
        """Send a system+human message pair and return the response text.

        Retries up to 3 times with exponential backoff on transient OpenAI errors
        (rate limit, connection, timeout). Non-transient errors propagate immediately.
        """
        response = self._llm.invoke([("system", system_prompt), ("human", question)])
        content = response.content
        return content if isinstance(content, str) else str(content)
