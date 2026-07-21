from __future__ import annotations

from fastapi import Header

from app.config import settings
from app.domain.exceptions import AuthenticationError


async def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """FastAPI dependency: validates X-API-Key header against configured keys.

    Skips validation when API_KEYS is empty (no-auth mode).
    Raises AuthenticationError (→ 401) on missing or invalid key.
    """
    if not settings.api_keys:
        return
    if x_api_key is None or x_api_key not in settings.api_keys:
        raise AuthenticationError()
