from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from openai import APIConnectionError, APITimeoutError, RateLimitError

from app.adapters.outbound.openrouter_chat_model import OpenRouterChatModel


class TestOpenRouterChatModelBuild:
    def test_build_llm_uses_openrouter_base_url(self) -> None:
        with patch("app.adapters.outbound.openrouter_chat_model.settings") as mock_settings:
            mock_settings.openrouter_model = "anthropic/claude-sonnet-4-6"
            mock_settings.openrouter_base_url = "https://openrouter.ai/api/v1"
            mock_settings.openrouter_api_key = "test-key"
            mock_settings.openrouter_site_url = "https://aerorag.dev"
            mock_settings.llm_timeout = 60

            model = OpenRouterChatModel()

        assert model._llm.openai_api_base == "https://openrouter.ai/api/v1"
        assert model._llm.model_name == "anthropic/claude-sonnet-4-6"


class TestOpenRouterChatModelGenerate:
    def test_generate_returns_response_content(self) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="Per EASA Part-M p.12, ...")

        model = OpenRouterChatModel(llm=mock_llm)
        result = model.generate(system_prompt="You are AeroRAG.", question="What is required?")

        assert result == "Per EASA Part-M p.12, ..."
        mock_llm.invoke.assert_called_once_with(
            [("system", "You are AeroRAG."), ("human", "What is required?")]
        )

    def test_generate_stringifies_non_string_content(self) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=["part1", "part2"])

        model = OpenRouterChatModel(llm=mock_llm)
        result = model.generate(system_prompt="sys", question="q")

        assert result == "['part1', 'part2']"


class TestOpenRouterChatModelRetry:
    def test_retries_on_rate_limit_error(self) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = [
            RateLimitError(
                message="rate limited",
                response=MagicMock(status_code=429, headers={}),
                body=None,
            ),
            MagicMock(content="success"),
        ]

        model = OpenRouterChatModel(llm=mock_llm)
        result = model.generate(system_prompt="sys", question="q")

        assert result == "success"
        assert mock_llm.invoke.call_count == 2

    def test_retries_on_connection_error(self) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = [
            APIConnectionError(request=MagicMock()),
            MagicMock(content="recovered"),
        ]

        model = OpenRouterChatModel(llm=mock_llm)
        result = model.generate(system_prompt="sys", question="q")

        assert result == "recovered"
        assert mock_llm.invoke.call_count == 2

    def test_fails_after_max_retries(self) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = APITimeoutError(request=MagicMock())

        model = OpenRouterChatModel(llm=mock_llm)
        with pytest.raises(APITimeoutError):
            model.generate(system_prompt="sys", question="q")

        assert mock_llm.invoke.call_count == 3

    def test_no_retry_on_validation_error(self) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = ValueError("bad input")

        model = OpenRouterChatModel(llm=mock_llm)
        with pytest.raises(ValueError, match="bad input"):
            model.generate(system_prompt="sys", question="q")

        assert mock_llm.invoke.call_count == 1
