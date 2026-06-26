"""Tests for SummarizerAgent."""

from unittest.mock import Mock, patch

import pytest

from src.agents.base_agent import BaseAgent
from src.agents.summarizer_agent import SummarizerAgent


@pytest.mark.asyncio
async def test_summarizer_groups_articles_and_saves_digest(tmp_path):
    """SummarizerAgent should group topics and save a Markdown digest."""
    input_path = tmp_path / "filtered_articles.md"
    output_path = tmp_path / "summary.md"

    input_path.write_text(
        """# Filtered AI/ML Articles

---

## New Agent Framework

**Relevance Score:** 9

**Reasoning:** Introduces a framework for building production AI agents.

**Key Topics:** AI Agents, LLMs

---

## Efficient Computer Vision Models

**Relevance Score:** 8

**Reasoning:** Presents efficient neural-network architectures for vision tasks.

**Key Topics:** Computer Vision, Neural Networks
""",
        encoding="utf-8",
    )

    with patch.object(BaseAgent, "_configure_model"):
        agent = SummarizerAgent()

    agent._call_llm = Mock(
        side_effect=[
            "AI agent frameworks are moving toward more production-ready tooling.",
            "Computer vision research continues to focus on efficient architectures.",
        ]
    )

    result = await agent.execute(
        input_path=str(input_path),
        output_path=str(output_path),
    )

    digest = output_path.read_text(encoding="utf-8")

    assert result["success"] is True
    assert output_path.exists()
    assert agent._call_llm.call_count == 2
    assert "AI Agents (1 articles)" in digest
    assert "Computer Vision (1 articles)" in digest
    assert "production-ready tooling" in digest
    assert "efficient architectures" in digest
