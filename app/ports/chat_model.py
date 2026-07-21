from __future__ import annotations

from typing import Protocol


class ChatModelPort(Protocol):
    def generate(self, *, system_prompt: str, question: str) -> str: ...
