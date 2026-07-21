from __future__ import annotations

from typing import cast

from fastapi import Request

from app.application.query_service import RagQueryService


def get_query_service(request: Request) -> RagQueryService | None:
    return cast("RagQueryService | None", request.app.state.query_service)
