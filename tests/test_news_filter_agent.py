"""Tests for NewsFilterAgent."""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from src.agents.base_agent import BaseAgent
from src.agents.news_filter_agent import NewsFilterAgent
from src.tools.calculator import calculator
from src.tools.web_search import web_search


@pytest.mark.asyncio
async def test_agent_filters_articles():
    """Test that the agent filters AI-relevant articles correctly."""
    with tempfile.TemporaryDirectory() as tmpdir:
        input_file = Path(tmpdir) / "input.md"
        output_file = Path(tmpdir) / "output.md"

        input_file.write_text(
            """
## GPT-4 Released by OpenAI

**URL:** https://example.com/gpt4

OpenAI announces GPT-4 with enhanced capabilities.

---

## New JavaScript Framework

**URL:** https://example.com/js

React alternative for web development.
""",
            encoding="utf-8",
        )

        # Prevent creation of a real Gemini client in this unit test.
        with patch.object(BaseAgent, "_configure_model"):
            agent = NewsFilterAgent()

        agent._call_llm = Mock(
            side_effect=[
                json.dumps(
                    {
                        "relevant": True,
                        "relevance_score": 10,
                        "reasoning": "Major LLM release from OpenAI.",
                        "key_topics": ["LLM", "GPT-4"],
                    }
                ),
                json.dumps(
                    {
                        "relevant": False,
                        "relevance_score": 1,
                        "reasoning": "Web development topic, not AI/ML.",
                        "key_topics": [],
                    }
                ),
            ]
        )

        result = await agent.execute(
            str(input_file),
            str(output_file),
        )

        assert result["success"] is True
        assert output_file.exists()

        content = output_file.read_text(encoding="utf-8")

        assert "GPT-4 Released by OpenAI" in content
        assert "New JavaScript Framework" not in content
        assert agent._call_llm.call_count == 2


def test_tool_usage():
    """Test that tools are callable."""
    calculator_result = calculator("2 + 2")

    assert calculator_result["success"] is True
    assert calculator_result["result"] == 4

    search_result = web_search("AI news")

    assert search_result["success"] is True
    assert len(search_result["results"]) > 0
