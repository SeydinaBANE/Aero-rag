from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.exceptions import LLMGenerationError, RagChainNotReadyError


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RagChainNotReadyError)
    async def _handle_not_ready(request: Request, exc: RagChainNotReadyError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": "RAG chain not initialised"})

    @app.exception_handler(LLMGenerationError)
    async def _handle_llm_error(request: Request, exc: LLMGenerationError) -> JSONResponse:
        return JSONResponse(status_code=502, content={"detail": "LLM request failed"})
