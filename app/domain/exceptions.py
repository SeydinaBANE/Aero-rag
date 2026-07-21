from __future__ import annotations


class RagChainNotReadyError(Exception):
    """Raised when a query arrives before the RAG pipeline has finished initializing."""


class LLMGenerationError(Exception):
    """Raised when the chat model fails to produce an answer."""


class AuthenticationError(Exception):
    """Raised when the API key is missing or invalid."""


class UnknownIngestionSourceError(Exception):
    """Raised when an ingestion run is requested for an unregistered source name."""

    def __init__(self, name: str, available: list[str]) -> None:
        super().__init__(f"Unknown source: {name}. Available: {available}")
        self.name = name
        self.available = available
