from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

import structlog
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import settings
from app.middleware import correlation_id_middleware
from app.models import HealthResponse, QueryRequest, QueryResponse, SourceDocument
from app.rag.chain import build_chain, build_vectorstore

structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(
        getattr(logging, settings.log_level.upper(), logging.INFO)
    ),
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
)

logger = structlog.get_logger()

limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit])

_chain: Any = None
_vectorstore: Any = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    global _chain, _vectorstore
    logger.info("startup", msg="Building vectorstore and RAG chain")
    _vectorstore = build_vectorstore()
    _chain = build_chain(_vectorstore)
    logger.info("startup", msg="Ready")
    yield
    logger.info("shutdown", msg="Shutting down")


app = FastAPI(
    title="AeroRAG",
    description="Aviation Regulatory Intelligence — RAG-powered Q&A with citations",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/v1/docs",
    redoc_url="/v1/redoc",
    openapi_url="/v1/openapi.json",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.middleware("http")(correlation_id_middleware)


@app.post("/v1/query", response_model=QueryResponse, tags=["RAG"])
@limiter.limit(settings.rate_limit)
async def query(request: Request, body: QueryRequest) -> QueryResponse:
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

    if _chain is None:
        raise HTTPException(status_code=503, detail="RAG chain not initialised")

    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, _chain.invoke, body.question)
    except Exception as exc:
        logger.error("rag_error", error=str(exc), request_id=request_id)
        raise HTTPException(status_code=502, detail="LLM request failed") from exc

    sources = [
        SourceDocument(
            doc=doc.metadata.get("source", "unknown"),
            page=doc.metadata.get("page"),
            excerpt=doc.page_content[:400],
            score=doc.metadata.get("score"),
        )
        for doc in result.get("context", [])
    ]

    return QueryResponse(
        answer=result["answer"],
        sources=sources,
        model=settings.openrouter_model,
        request_id=request_id,
    )


@app.get("/health", response_model=HealthResponse, tags=["Ops"])
async def health() -> HealthResponse:
    db_status = "ok"
    try:
        if _vectorstore is not None:
            _vectorstore.similarity_search("ping", k=1)
    except Exception:
        db_status = "degraded"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        db=db_status,
        model=settings.openrouter_model,
    )
