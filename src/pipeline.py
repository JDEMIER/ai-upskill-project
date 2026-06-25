"""Complete pipeline: Fetch -> Filter."""

import asyncio
from pathlib import Path

from src.agents.news_filter_agent import NewsFilterAgent
from src.factories.fetcher_factory import FetcherFactory
from src.orchestrator import FetchOrchestrator
from src.storage.markdown_storage import MarkdownStorage
from src.transformers.article_transformer import ArticleTransformer


async def run_pipeline() -> None:
    """
    Run complete pipeline.

    1. Fetch articles.
    2. Combine them into one Markdown file.
    3. Filter them with the AI agent.
    """
    print("=" * 60)
    print("  Complete Pipeline: Fetch + Filter")
    print("=" * 60)

    transformer = ArticleTransformer()
    storage = MarkdownStorage("data/articles")

    fetchers = [
        FetcherFactory.create("hackernews", transformer, storage),
        FetcherFactory.create(
            "rss",
            transformer,
            storage,
            feed_url="https://hnrss.org/frontpage",
        ),
        FetcherFactory.create("github", transformer, storage),
    ]

    # Step 1: Fetch articles
    print("\n📰 Step 1: Fetching articles...")

    orchestrator = FetchOrchestrator(
        fetchers=fetchers,
        storage=storage,
        transformer=transformer,
    )

    articles = await orchestrator.fetch_all()

    fetch_output = storage.save(articles, "all_articles.md")

    print(f"✅ Fetched {len(articles)} articles")
    print(f"   Saved to: {fetch_output}")

    # Step 2: Filter with AI
    print("\n🤖 Step 2: Filtering with AI...")

    agent = NewsFilterAgent()
    filter_output = Path("data/context/filtered_articles.md")

    await agent.execute(
        input_path=str(fetch_output),
        output_path=str(filter_output),
    )

    print("\n" + "=" * 60)
    print("🎉 Pipeline complete!")
    print(f"   1. Fetched: {fetch_output}")
    print(f"   2. Filtered: {filter_output}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_pipeline())
