from __future__ import annotations

from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.adapters.inbound.api.dependencies import get_query_service
from app.domain.exceptions import LLMGenerationError
from app.domain.models import Answer, HealthStatus, RetrievedChunk
from app.main import app


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def _clear_dependency_overrides() -> Generator[None, None, None]:
    yield
    app.dependency_overrides.clear()


@pytest.fixture()
def mock_query_service() -> MagicMock:
    service = MagicMock()
    service.answer = MagicMock(
        return_value=Answer(
            text="Per EASA Part-M p.12, maintenance must be performed by an approved org.",
            sources=[
                RetrievedChunk(
                    content="EASA Part-M Section A...",
                    source="EASA Part-M",
                    page=12,
                    score=0.91,
                )
            ],
        )
    )
    service.check_health = MagicMock(return_value=HealthStatus(status="ok", db="ok"))
    return service


class TestQueryEndpoint:
    def test_query_returns_answer_and_sources(
        self, client: TestClient, mock_query_service: MagicMock
    ) -> None:
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        response = client.post("/v1/query", json={"question": "What are EASA Part-M requirements?"})

        assert response.status_code == 200
        body = response.json()
        assert "answer" in body
        assert len(body["sources"]) == 1
        assert body["sources"][0]["doc"] == "EASA Part-M"
        assert body["sources"][0]["page"] == 12
        assert "request_id" in body

    def test_query_passes_top_k_to_service(
        self, client: TestClient, mock_query_service: MagicMock
    ) -> None:
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        client.post(
            "/v1/query", json={"question": "What are EASA Part-M requirements?", "top_k": 8}
        )

        mock_query_service.answer.assert_called_once_with(
            "What are EASA Part-M requirements?", top_k=8
        )

    def test_query_too_short_returns_422(self, client: TestClient) -> None:
        response = client.post("/v1/query", json={"question": "Hi"})
        assert response.status_code == 422

    def test_query_missing_field_returns_422(self, client: TestClient) -> None:
        response = client.post("/v1/query", json={})
        assert response.status_code == 422

    def test_query_llm_failure_returns_502(
        self, client: TestClient, mock_query_service: MagicMock
    ) -> None:
        mock_query_service.answer = MagicMock(side_effect=LLMGenerationError("OpenRouter timeout"))
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        response = client.post("/v1/query", json={"question": "What is EASA Part-M?"})

        assert response.status_code == 502

    def test_query_chain_not_initialised_returns_503(self, client: TestClient) -> None:
        response = client.post("/v1/query", json={"question": "What is EASA Part-M?"})
        assert response.status_code == 503

    def test_x_request_id_forwarded(
        self, client: TestClient, mock_query_service: MagicMock
    ) -> None:
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        response = client.post(
            "/v1/query",
            json={"question": "What is EASA Part-M?"},
            headers={"X-Request-ID": "test-id-123"},
        )

        assert response.headers.get("X-Request-ID") == "test-id-123"


class TestApiKeyAuth:
    def test_query_without_api_key_when_required_returns_401(
        self, client: TestClient, mock_query_service: MagicMock
    ) -> None:
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        with patch("app.adapters.inbound.api.auth.settings") as mock_settings:
            mock_settings.api_keys = ["valid-key"]
            response = client.post("/v1/query", json={"question": "What is EASA Part-M?"})

        assert response.status_code == 401

    def test_query_with_wrong_api_key_returns_401(
        self, client: TestClient, mock_query_service: MagicMock
    ) -> None:
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        with patch("app.adapters.inbound.api.auth.settings") as mock_settings:
            mock_settings.api_keys = ["valid-key"]
            response = client.post(
                "/v1/query",
                json={"question": "What is EASA Part-M?"},
                headers={"X-API-Key": "wrong-key"},
            )

        assert response.status_code == 401

    def test_query_with_valid_api_key_returns_200(
        self, client: TestClient, mock_query_service: MagicMock
    ) -> None:
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        with patch("app.adapters.inbound.api.auth.settings") as mock_settings:
            mock_settings.api_keys = ["valid-key"]
            response = client.post(
                "/v1/query",
                json={"question": "What is EASA Part-M?"},
                headers={"X-API-Key": "valid-key"},
            )

        assert response.status_code == 200

    def test_query_without_key_when_no_keys_configured_returns_200(
        self, client: TestClient, mock_query_service: MagicMock
    ) -> None:
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        with patch("app.adapters.inbound.api.auth.settings") as mock_settings:
            mock_settings.api_keys = []
            response = client.post("/v1/query", json={"question": "What is EASA Part-M?"})

        assert response.status_code == 200


class TestHealthEndpoint:
    def test_health_ok(self, client: TestClient, mock_query_service: MagicMock) -> None:
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_health_db_degraded(self, client: TestClient, mock_query_service: MagicMock) -> None:
        mock_query_service.check_health = MagicMock(
            return_value=HealthStatus(status="degraded", db="degraded")
        )
        app.dependency_overrides[get_query_service] = lambda: mock_query_service

        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["db"] == "degraded"

    def test_health_not_initialised_returns_503(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 503
