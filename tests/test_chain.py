from __future__ import annotations

from unittest.mock import MagicMock, patch

from app.rag.prompts import RAG_PROMPT


class TestRAGPrompt:
    def test_prompt_contains_context_variable(self) -> None:
        variables = RAG_PROMPT.input_variables
        assert "context" in variables
        assert "input" in variables

    def test_prompt_enforces_citation_instructions(self) -> None:
        system_message = RAG_PROMPT.messages[0]
        content = system_message.prompt.template
        assert (
            "cite" in content.lower()
            or "citation" in content.lower()
            or "source" in content.lower()
        )

    def test_prompt_format(self) -> None:
        formatted = RAG_PROMPT.format_messages(
            context="EASA Part-M page 12: maintenance is required.",
            input="What does EASA require?",
        )
        assert len(formatted) == 2
        assert "EASA Part-M" in formatted[0].content


class TestBuildChain:
    def test_build_chain_returns_runnable(self) -> None:
        mock_vs = MagicMock()
        mock_vs.as_retriever.return_value = MagicMock()

        mock_llm = MagicMock()

        with (
            patch("app.rag.chain.build_vectorstore", return_value=mock_vs),
            patch("app.rag.chain.build_llm", return_value=mock_llm),
            patch("app.rag.chain.build_retriever", return_value=MagicMock()),
        ):
            from app.rag.chain import build_chain

            chain = build_chain(mock_vs)

        assert chain is not None

    def test_build_llm_uses_openrouter_base_url(self) -> None:
        with patch("app.rag.chain.settings") as mock_settings:
            mock_settings.openrouter_model = "anthropic/claude-sonnet-4-6"
            mock_settings.openrouter_base_url = "https://openrouter.ai/api/v1"
            mock_settings.openrouter_api_key = "test-key"
            mock_settings.openrouter_site_url = "https://aerorag.dev"

            from app.rag.chain import build_llm

            llm = build_llm()

        assert llm.openai_api_base == "https://openrouter.ai/api/v1"
        assert llm.model_name == "anthropic/claude-sonnet-4-6"
