"""Persist Article collections as Markdown documents."""

from datetime import datetime
from pathlib import Path

from src.models.article import Article
from src.storage.base_storage import ArticleStorage


class MarkdownStorage(ArticleStorage):
    """
    Save Article collections as Markdown files.

    Single responsibility: persist already-created Article objects.
    """

    def __init__(self, base_path: str | Path = "data/articles") -> None:
        """Set the directory where Markdown documents will be stored."""
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        articles: list[Article],
        filename: str | None = None,
    ) -> Path:
        """
        Save articles to one Markdown document.

        Args:
            articles: Already-normalized Article objects to persist.
            filename: Optional output filename.

        Returns:
            Path of the created Markdown file.
        """
        filepath = self.base_path / (filename or self._build_filename())

        filepath.write_text(
            self._build_document(articles),
            encoding="utf-8",
        )

        print(f"💾 Saved {len(articles)} articles to: {filepath}")
        return filepath

    @staticmethod
    def _build_filename() -> str:
        """Create a default timestamped Markdown filename."""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        return f"articles_{timestamp}.md"

    @staticmethod
    def _build_document(articles: list[Article]) -> str:
        """Build the complete Markdown document before writing it."""
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        header = (
            "# News Articles\n\n"
            f"**Generated:** {generated_at}\n\n"
            f"**Total Articles:** {len(articles)}"
        )

        article_sections = [article.to_markdown().rstrip() for article in articles]

        if not article_sections:
            return f"{header}\n"

        return f"{header}\n\n---\n\n" + "\n\n---\n\n".join(article_sections) + "\n"
