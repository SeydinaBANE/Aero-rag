from __future__ import annotations

from fastapi import Header

from app.config import settings
from app.domain.exceptions import AuthenticationError


async def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if not settings.api_keys:
        return
    if x_api_key is None or x_api_key not in settings.api_keys:
        raise AuthenticationError()
