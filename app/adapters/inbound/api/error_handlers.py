from __future__ import annotations

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.exceptions import (
    AuthenticationError,
    LLMGenerationError,
    RagChainNotReadyError,
)

logger = structlog.get_logger()


def register_exception_handlers(app: FastAPI) -> None:
    """Register domain-exception-to-HTTP-response mappings on the FastAPI app."""

    @app.exception_handler(AuthenticationError)
    async def _handle_auth(request: Request, exc: AuthenticationError) -> JSONResponse:
        logger.warning("auth_failed", path=request.url.path)
        return JSONResponse(status_code=401, content={"detail": "Invalid or missing API key"})

    @app.exception_handler(RagChainNotReadyError)
    async def _handle_not_ready(request: Request, exc: RagChainNotReadyError) -> JSONResponse:
        logger.warning("rag_not_ready", path=request.url.path)
        return JSONResponse(status_code=503, content={"detail": "RAG chain not initialised"})

    @app.exception_handler(LLMGenerationError)
    async def _handle_llm_error(request: Request, exc: LLMGenerationError) -> JSONResponse:
        logger.error("llm_error", path=request.url.path, error=str(exc))
        return JSONResponse(status_code=502, content={"detail": "LLM request failed"})
