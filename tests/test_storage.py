"""Tests for MarkdownStorage."""

from datetime import datetime

from src.models.article import Article
from src.storage.markdown_storage import MarkdownStorage


def make_article(number: int = 1) -> Article:
    """Create a reusable test article."""
    return Article(
        title=f"Test article {number}",
        url=f"https://example.com/{number}",
        published_at=datetime(2026, 6, 24, 10, 30),
        source="test",
        summary=f"Summary {number}.",
        score=number,
    )


def test_storage_saves_one_article(tmp_path) -> None:
    """Storage should persist one article in a Markdown file."""
    storage = MarkdownStorage(tmp_path)

    file_path = storage.save([make_article()], "one_article.md")

    assert file_path.exists()

    content = file_path.read_text(encoding="utf-8")
    assert "# News Articles" in content
    assert "**Total Articles:** 1" in content
    assert "Test article 1" in content
    assert "https://example.com/1" in content


def test_storage_saves_multiple_articles(tmp_path) -> None:
    """Storage should persist every supplied article."""
    storage = MarkdownStorage(tmp_path)

    file_path = storage.save(
        [make_article(1), make_article(2), make_article(3)],
        "multiple_articles.md",
    )

    content = file_path.read_text(encoding="utf-8")

    assert "**Total Articles:** 3" in content
    assert "Test article 1" in content
    assert "Test article 2" in content
    assert "Test article 3" in content


def test_storage_generates_filename_when_omitted(tmp_path) -> None:
    """Storage should create a default Markdown filename."""
    storage = MarkdownStorage(tmp_path)

    file_path = storage.save([make_article()])

    assert file_path.exists()
    assert file_path.suffix == ".md"
    assert file_path.name.startswith("articles_")


def test_storage_creates_missing_directory(tmp_path) -> None:
    """Storage should create its base directory when needed."""
    new_directory = tmp_path / "nested" / "articles"

    storage = MarkdownStorage(new_directory)

    assert new_directory.exists()
    assert storage.base_path == new_directory
