from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.adapters.inbound.api.error_handlers import register_exception_handlers
from app.adapters.inbound.api.rate_limit import limiter
from app.adapters.inbound.api.routers import router
from app.adapters.outbound.langchain_vectorstore import LangchainPgVectorStore
from app.adapters.outbound.openrouter_chat_model import OpenRouterChatModel
from app.application.query_service import RagQueryService
from app.config import settings
from app.middleware import SecurityHeadersMiddleware, correlation_id_middleware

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


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """FastAPI lifespan: initialise adapters on startup, clean up on shutdown."""
    logger.info("startup", msg="Building vectorstore and RAG chain")
    vector_store = LangchainPgVectorStore()
    chat_model = OpenRouterChatModel()
    app.state.query_service = RagQueryService(
        vector_store, chat_model, score_threshold=settings.retriever_score_threshold
    )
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
app.state.query_service = None
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]
register_exception_handlers(app)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.middleware("http")(correlation_id_middleware)

app.include_router(router)
