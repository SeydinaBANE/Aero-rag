from __future__ import annotations

from typing import Protocol


class ChatModelPort(Protocol):
    """Outbound port: generates a text answer from a system prompt and user question."""

    def generate(self, *, system_prompt: str, question: str) -> str: ...
