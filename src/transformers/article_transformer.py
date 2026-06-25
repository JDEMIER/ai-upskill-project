"""Transform source-specific payloads into Article objects."""

import html
import re
from datetime import datetime
from typing import Any

from src.models.article import Article


class ArticleTransformer:
    """
    Convert raw payloads from news sources into Article objects.

    Single responsibility: transformation and normalization of source data.
    """

    def transform_hackernews(self, raw_data: list[dict]) -> list[Article]:
        """Transform a list of Hacker News items into Articles."""
        articles = []

        for item in raw_data:
            article = self.transform_hackernews_item(item)

            if article is not None:
                articles.append(article)

        return articles

    def transform_hackernews_item(
        self,
        item: dict[str, Any],
    ) -> Article | None:
        """Convert one Hacker News API item into an Article."""
        url = item.get("url")

        if not url:
            return None

        return Article(
            title=item.get("title", "No title"),
            url=url,
            published_at=datetime.fromtimestamp(item.get("time", 0)),
            source="hackernews",
            summary=(item.get("text") or "")[:200],
            score=item.get("score", 0),
        )

    def transform_rss(self, entries) -> list[Article]:
        """Transform RSS entries into Articles."""
        articles = []

        for entry in entries:
            article = self.transform_rss_entry(entry)

            if article is not None:
                articles.append(article)

        return articles

    def transform_rss_entry(self, entry: Any) -> Article | None:
        """Convert one RSS entry into an Article."""
        url = entry.get("link", "")

        if not url:
            return None

        raw_summary = entry.get(
            "summary",
            entry.get("description", ""),
        )

        return Article(
            title=entry.get("title", "No title"),
            url=url,
            published_at=self._parse_rss_date(entry),
            source="rss",
            summary=self._clean_html(raw_summary)[:200],
        )

    @staticmethod
    def _parse_rss_date(entry: Any) -> datetime:
        """Read a parsed RSS publication date when it is available."""
        parsed_date = entry.get("published_parsed") or entry.get("updated_parsed")

        if parsed_date:
            return datetime(*parsed_date[:6])

        return datetime.now()

    @staticmethod
    def _clean_html(text: str) -> str:
        """Remove HTML markup from RSS summaries."""
        without_tags = re.sub(r"<[^>]+>", "", text)
        return html.unescape(without_tags).strip()
