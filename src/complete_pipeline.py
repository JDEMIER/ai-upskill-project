"""Complete multi-agent pipeline with MCP."""

import asyncio
from pathlib import Path

from src.agents.news_filter_agent import NewsFilterAgent
from src.agents.summarizer_agent import SummarizerAgent
from src.agents.writer_agent import WriterAgent
from src.database.db_manager import DatabaseManager
from src.fetchers.github_trending_fetcher import GitHubTrendingFetcher
from src.fetchers.hackernews_fetcher import HackerNewsFetcher
from src.fetchers.rss_fetcher import RSSFetcher
from src.models.article import Article
from src.orchestrator import FetchOrchestrator
from src.storage.markdown_storage import MarkdownStorage
from src.transformers.article_transformer import ArticleTransformer


def build_fetch_orchestrator() -> FetchOrchestrator:
    """Create the fetch orchestration dependencies for the pipeline."""
    transformer = ArticleTransformer()
    storage = MarkdownStorage("data/articles")

    fetchers = [
        HackerNewsFetcher(transformer, storage),
        RSSFetcher(
            "https://hnrss.org/frontpage",
            transformer,
            storage,
        ),
        GitHubTrendingFetcher(transformer, storage),
    ]

    return FetchOrchestrator(
        fetchers=fetchers,
        storage=storage,
        transformer=transformer,
    )


async def save_articles_to_database(
    articles: list[Article],
    database: DatabaseManager,
) -> int:
    """Persist fetched articles to SQLite and return the total stored count."""
    await database.initialize()

    for article in articles:
        await database.insert_article(
            {
                "title": article.title,
                "url": article.url,
                "source": article.source,
                "published_at": article.published_at.isoformat(),
                "summary": article.summary,
                "score": article.score,
            }
        )

    database_articles = await database.query_articles(limit=1000)
    return len(database_articles)


async def run_complete_pipeline() -> None:
    """
    Run the complete AI agent pipeline.

    Steps:
    1. Fetch articles.
    2. Persist them in SQLite.
    3. Filter AI/ML-relevant articles.
    4. Summarize filtered articles by topic.
    5. Write a newsletter.
    """
    print("=" * 70)
    print("  Complete AI Agent Pipeline with MCP")
    print("=" * 70)

    articles_dir = Path("data/articles")
    context_dir = Path("data/context")
    output_dir = Path("data/output")

    fetch_output = articles_dir / "all_articles.md"
    filter_output = context_dir / "filtered_articles.md"
    summary_output = context_dir / "summary.md"
    newsletter_output = output_dir / "newsletter.md"

    print("\n📰 Step 1: Fetching articles from sources...")
    orchestrator = build_fetch_orchestrator()
    articles = await orchestrator.fetch_all()
    orchestrator.storage.save(articles, fetch_output.name)
    print(f"✅ Fetched {len(articles)} articles → {fetch_output}")

    print("\n💾 Step 2: Saving to database...")
    database = DatabaseManager()
    total_database_articles = await save_articles_to_database(
        articles,
        database,
    )
    print(f"✅ Database has {total_database_articles} total articles")

    print("\n🤖 Step 3: Filtering with AI agent...")
    filter_agent = NewsFilterAgent()
    await filter_agent.execute(
        input_path=str(fetch_output),
        output_path=str(filter_output),
    )
    print(f"✅ Filtered articles → {filter_output}")

    print("\n📝 Step 4: Summarizing with AI agent...")
    summarizer = SummarizerAgent()
    await summarizer.execute(
        input_path=str(filter_output),
        output_path=str(summary_output),
    )
    print(f"✅ Summary → {summary_output}")

    print("\n✍️ Step 5: Writing newsletter...")
    writer = WriterAgent()
    await writer.execute(
        input_path=str(summary_output),
        output_path=str(newsletter_output),
    )
    print(f"✅ Newsletter → {newsletter_output}")

    print("\n" + "=" * 70)
    print("🎉 Complete Pipeline Success!")
    print("=" * 70)
    print("\n📊 Pipeline Summary:")
    print(f"   1. Fetched: {len(articles)} articles")
    print(f"   2. Database: {total_database_articles} total articles")
    print(f"   3. Filtered: {filter_output}")
    print(f"   4. Summarized: {summary_output}")
    print(f"   5. Newsletter: {newsletter_output}")


if __name__ == "__main__":
    asyncio.run(run_complete_pipeline())
