from __future__ import annotations

from langchain_openai import ChatOpenAI

from app.config import settings


class OpenRouterChatModel:
    def __init__(self, llm: ChatOpenAI | None = None) -> None:
        self._llm = llm or self._build_llm()

    @staticmethod
    def _build_llm() -> ChatOpenAI:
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

    def generate(self, *, system_prompt: str, question: str) -> str:
        response = self._llm.invoke([("system", system_prompt), ("human", question)])
        content = response.content
        return content if isinstance(content, str) else str(content)
