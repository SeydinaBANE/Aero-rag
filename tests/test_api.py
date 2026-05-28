from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document

from app.main import app


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def mock_chain() -> MagicMock:
    chain = MagicMock()
    chain.invoke = MagicMock(
        return_value={
            "answer": "Per EASA Part-M p.12, maintenance must be performed by an approved org.",
            "context": [
                Document(
                    page_content="EASA Part-M Section A...",
                    metadata={"source": "EASA Part-M", "page": 12, "score": 0.91},
                )
            ],
        }
    )
    return chain


class TestQueryEndpoint:
    def test_query_returns_answer_and_sources(
        self, client: TestClient, mock_chain: MagicMock
    ) -> None:
        with (
            patch("app.main._chain", mock_chain),
            patch("app.main._vectorstore", MagicMock()),
        ):
            response = client.post(
                "/v1/query", json={"question": "What are EASA Part-M requirements?"}
            )

        assert response.status_code == 200
        body = response.json()
        assert "answer" in body
        assert len(body["sources"]) == 1
        assert body["sources"][0]["doc"] == "EASA Part-M"
        assert body["sources"][0]["page"] == 12
        assert "request_id" in body

    def test_query_too_short_returns_422(self, client: TestClient) -> None:
        response = client.post("/v1/query", json={"question": "Hi"})
        assert response.status_code == 422

    def test_query_missing_field_returns_422(self, client: TestClient) -> None:
        response = client.post("/v1/query", json={})
        assert response.status_code == 422

    def test_query_llm_failure_returns_502(self, client: TestClient) -> None:
        chain = MagicMock()
        chain.invoke = MagicMock(side_effect=RuntimeError("OpenRouter timeout"))

        with (
            patch("app.main._chain", chain),
            patch("app.main._vectorstore", MagicMock()),
        ):
            response = client.post("/v1/query", json={"question": "What is EASA Part-M?"})

        assert response.status_code == 502

    def test_query_chain_not_initialised_returns_503(self, client: TestClient) -> None:
        with patch("app.main._chain", None):
            response = client.post("/v1/query", json={"question": "What is EASA Part-M?"})
        assert response.status_code == 503

    def test_x_request_id_forwarded(self, client: TestClient, mock_chain: MagicMock) -> None:
        with (
            patch("app.main._chain", mock_chain),
            patch("app.main._vectorstore", MagicMock()),
        ):
            response = client.post(
                "/v1/query",
                json={"question": "What is EASA Part-M?"},
                headers={"X-Request-ID": "test-id-123"},
            )

        assert response.headers.get("X-Request-ID") == "test-id-123"


class TestHealthEndpoint:
    def test_health_ok(self, client: TestClient) -> None:
        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = []

        with patch("app.main._vectorstore", mock_vs):
            response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_health_db_degraded(self, client: TestClient) -> None:
        mock_vs = MagicMock()
        mock_vs.similarity_search.side_effect = RuntimeError("DB unreachable")

        with patch("app.main._vectorstore", mock_vs):
            response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["db"] == "degraded"
