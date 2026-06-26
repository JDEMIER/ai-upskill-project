"""Integration tests for the complete multi-agent pipeline."""

from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch

import pytest

from src.complete_pipeline import run_complete_pipeline
from src.models.article import Article
from pathlib import Path


@pytest.mark.asyncio
async def test_complete_pipeline_orchestrates_all_steps():
    """The complete pipeline should invoke fetch, database, and all agents."""
    article = Article(
        title="AI Agent Framework",
        url="https://example.com/ai-agent-framework",
        published_at=datetime(2026, 6, 25, 12, 0),
        source="test",
        summary="A framework for building AI agents.",
        score=9,
    )

    storage = Mock()
    orchestrator = Mock()
    orchestrator.storage = storage
    orchestrator.fetch_all = AsyncMock(return_value=[article])

    database = Mock()
    database.initialize = AsyncMock()
    database.insert_article = AsyncMock()
    database.query_articles = AsyncMock(return_value=[article])

    filter_agent = Mock()
    filter_agent.execute = AsyncMock(return_value={"success": True})

    summarizer_agent = Mock()
    summarizer_agent.execute = AsyncMock(return_value={"success": True})

    writer_agent = Mock()
    writer_agent.execute = AsyncMock(return_value={"success": True})

    with (
        patch(
            "src.complete_pipeline.build_fetch_orchestrator",
            return_value=orchestrator,
        ),
        patch(
            "src.complete_pipeline.DatabaseManager",
            return_value=database,
        ),
        patch(
            "src.complete_pipeline.NewsFilterAgent",
            return_value=filter_agent,
        ),
        patch(
            "src.complete_pipeline.SummarizerAgent",
            return_value=summarizer_agent,
        ),
        patch(
            "src.complete_pipeline.WriterAgent",
            return_value=writer_agent,
        ),
    ):
        await run_complete_pipeline()

    orchestrator.fetch_all.assert_awaited_once()
    storage.save.assert_called_once_with([article], "all_articles.md")

    database.initialize.assert_awaited_once()
    database.insert_article.assert_awaited_once()
    database.query_articles.assert_awaited_once_with(limit=1000)

    filter_agent.execute.assert_awaited_once_with(
        input_path=str(Path("data/articles/all_articles.md")),
        output_path=str(Path("data/context/filtered_articles.md")),
    )
    summarizer_agent.execute.assert_awaited_once_with(
        input_path=str(Path("data/context/filtered_articles.md")),
        output_path=str(Path("data/context/summary.md")),
    )
    writer_agent.execute.assert_awaited_once_with(
        input_path=str(Path("data/context/summary.md")),
        output_path=str(Path("data/output/newsletter.md")),
    )
