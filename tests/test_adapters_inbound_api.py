from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.adapters.inbound.api.auth import verify_api_key
from app.adapters.inbound.api.dependencies import get_query_service
from app.adapters.inbound.api.error_handlers import register_exception_handlers
from app.adapters.inbound.api.schemas import (
    HealthResponse,
    QueryRequest,
    QueryResponse,
    SourceDocument,
)
from app.domain.exceptions import AuthenticationError, LLMGenerationError, RagChainNotReadyError


class TestQueryRequestSchema:
    def test_defaults_top_k_to_five(self) -> None:
        request = QueryRequest(question="What are EASA Part-M requirements?")
        assert request.top_k == 5

    def test_rejects_question_below_min_length(self) -> None:
        with pytest.raises(ValidationError):
            QueryRequest(question="Hi")

    def test_rejects_top_k_above_max(self) -> None:
        with pytest.raises(ValidationError):
            QueryRequest(question="What are EASA Part-M requirements?", top_k=21)


class TestSourceDocumentSchema:
    def test_optional_fields_default_to_none(self) -> None:
        doc = SourceDocument(doc="EASA Part-M", excerpt="text")
        assert doc.page is None
        assert doc.score is None


class TestQueryResponseSchema:
    def test_sources_default_to_empty_list(self) -> None:
        response = QueryResponse(answer="text", model="m", request_id="r1")
        assert response.sources == []


class TestHealthResponseSchema:
    def test_fields_round_trip(self) -> None:
        response = HealthResponse(status="ok", db="ok", model="m")
        assert response.status == "ok"


class TestGetQueryService:
    def test_returns_service_when_ready(self) -> None:
        fake_service = object()
        request = SimpleNamespace(
            app=SimpleNamespace(state=SimpleNamespace(query_service=fake_service))
        )

        result = get_query_service(cast(Any, request))

        assert result is fake_service

    def test_returns_none_when_not_ready(self) -> None:
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(query_service=None)))

        assert get_query_service(cast(Any, request)) is None


class TestVerifyApiKey:
    @pytest.mark.asyncio()
    async def test_passes_when_no_keys_configured(self) -> None:
        from unittest.mock import patch

        with patch("app.adapters.inbound.api.auth.settings") as mock_settings:
            mock_settings.api_keys = []
            await verify_api_key(x_api_key=None)

    @pytest.mark.asyncio()
    async def test_rejects_missing_key(self) -> None:
        from unittest.mock import patch

        with patch("app.adapters.inbound.api.auth.settings") as mock_settings:
            mock_settings.api_keys = ["valid-key"]
            with pytest.raises(AuthenticationError):
                await verify_api_key(x_api_key=None)

    @pytest.mark.asyncio()
    async def test_rejects_invalid_key(self) -> None:
        from unittest.mock import patch

        with patch("app.adapters.inbound.api.auth.settings") as mock_settings:
            mock_settings.api_keys = ["valid-key"]
            with pytest.raises(AuthenticationError):
                await verify_api_key(x_api_key="wrong-key")

    @pytest.mark.asyncio()
    async def test_accepts_valid_key(self) -> None:
        from unittest.mock import patch

        with patch("app.adapters.inbound.api.auth.settings") as mock_settings:
            mock_settings.api_keys = ["valid-key"]
            await verify_api_key(x_api_key="valid-key")


class TestErrorHandlers:
    def test_rag_chain_not_ready_maps_to_503(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)

        @app.get("/boom-not-ready")
        def boom() -> None:
            raise RagChainNotReadyError("not ready")

        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/boom-not-ready")

        assert response.status_code == 503

    def test_llm_generation_error_maps_to_502(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)

        @app.get("/boom-llm")
        def boom() -> None:
            raise LLMGenerationError("timeout")

        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/boom-llm")

        assert response.status_code == 502

    def test_authentication_error_maps_to_401(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)

        @app.get("/boom-auth")
        def boom() -> None:
            raise AuthenticationError()

        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/boom-auth")

        assert response.status_code == 401
