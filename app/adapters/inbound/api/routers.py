from __future__ import annotations

import asyncio
import uuid
from functools import partial

from fastapi import APIRouter, Depends, Request

from app.adapters.inbound.api.auth import verify_api_key
from app.adapters.inbound.api.dependencies import get_query_service
from app.adapters.inbound.api.rate_limit import limiter
from app.adapters.inbound.api.schemas import (
    HealthResponse,
    QueryRequest,
    QueryResponse,
    SourceDocument,
)
from app.application.query_service import RagQueryService
from app.config import settings
from app.domain.exceptions import RagChainNotReadyError
from app.domain.models import Answer, HealthStatus

router = APIRouter()


@router.post("/v1/query", response_model=QueryResponse, tags=["RAG"])
@limiter.limit(settings.rate_limit)
async def query(
    request: Request,
    body: QueryRequest,
    _auth: None = Depends(verify_api_key),
    query_service: RagQueryService | None = Depends(get_query_service),
) -> QueryResponse:
    """Answer a natural-language aviation question with cited sources."""
    if query_service is None:
        raise RagChainNotReadyError("RAG chain not initialised")

    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

    loop = asyncio.get_event_loop()
    answer: Answer = await loop.run_in_executor(
        None, partial(query_service.answer, body.question, top_k=body.top_k)
    )

    sources = [
        SourceDocument(
            doc=chunk.source,
            page=chunk.page,
            excerpt=chunk.content[:400],
            score=chunk.score,
        )
        for chunk in answer.sources
    ]

    return QueryResponse(
        answer=answer.text,
        sources=sources,
        model=settings.openrouter_model,
        request_id=request_id,
    )


@router.get("/health", response_model=HealthResponse, tags=["Ops"])
async def health(
    query_service: RagQueryService | None = Depends(get_query_service),
) -> HealthResponse:
    """Return API and database health status."""
    if query_service is None:
        raise RagChainNotReadyError("RAG chain not initialised")

    loop = asyncio.get_event_loop()
    status: HealthStatus = await loop.run_in_executor(None, query_service.check_health)
    return HealthResponse(status=status.status, db=status.db, model=settings.openrouter_model)
