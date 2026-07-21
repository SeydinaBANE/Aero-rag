from __future__ import annotations

from typing import cast

from fastapi import Request

from app.application.query_service import RagQueryService


def get_query_service(request: Request) -> RagQueryService | None:
    """FastAPI dependency: retrieves the RagQueryService from app state."""
    return cast("RagQueryService | None", request.app.state.query_service)
