from __future__ import annotations

from typing import cast

from fastapi import Request

from app.application.query_service import RagQueryService
from app.domain.exceptions import RagChainNotReadyError


def get_query_service(request: Request) -> RagQueryService:
    service = request.app.state.query_service
    if service is None:
        raise RagChainNotReadyError("RAG chain not initialised")
    return cast(RagQueryService, service)
