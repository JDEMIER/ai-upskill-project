"""Agent that summarizes filtered articles."""

import asyncio
import re
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent
from src.skills.search_skill import SearchSkill


class SummarizerAgent(BaseAgent):
    """
    Summarize filtered articles into a daily digest.

    The agent can use SearchSkill later to retrieve additional article context.
    """

    def __init__(self) -> None:
        super().__init__()
        self.search_skill = SearchSkill()

    async def _load_context(self, input_path: str) -> dict[str, Any]:
        """Load filtered articles from Markdown."""
        print(f"📖 Loading filtered articles from {input_path}")

        content = Path(input_path).read_text(encoding="utf-8")
        articles = self._parse_markdown(content)

        print(f"   Found {len(articles)} filtered articles")
        return {"articles": articles}

    @staticmethod
    def _parse_markdown(content: str) -> list[dict[str, Any]]:
        """Parse filtered-article Markdown into structured records."""
        articles = []

        for section in content.split("---"):
            if "##" not in section:
                continue

            title_match = re.search(r"## (.+)", section)
            if not title_match:
                continue

            title = title_match.group(1).strip()

            score_match = re.search(r"\*\*Relevance Score:\*\* (\d+)", section)
            relevance = int(score_match.group(1)) if score_match else 0

            reason_match = re.search(r"\*\*Reasoning:\*\* (.+)", section)
            reasoning = reason_match.group(1).strip() if reason_match else ""

            topics_match = re.search(r"\*\*Key Topics:\*\* (.+)", section)
            topics = topics_match.group(1).strip() if topics_match else ""

            articles.append(
                {
                    "title": title,
                    "relevance": relevance,
                    "reasoning": reasoning,
                    "topics": topics,
                }
            )

        return articles

    async def _process(self, context: dict[str, Any]) -> dict[str, Any]:
        """Group filtered articles by topic and summarize each group."""
        articles = context["articles"]

        print(f"📝 Summarizing {len(articles)} articles...")

        topics: dict[str, list[dict[str, Any]]] = {}

        for article in articles:
            primary_topic = article["topics"].split(",")[0].strip()
            topic = primary_topic or "Other"

            topics.setdefault(topic, []).append(article)

        summaries = {}

        for topic, topic_articles in topics.items():
            print(f"   Summarizing {topic}: {len(topic_articles)} articles")
            summaries[topic] = await self._summarize_topic(
                topic,
                topic_articles,
            )

        return {
            "topics": topics,
            "summaries": summaries,
            "total_articles": len(articles),
        }

    async def _summarize_topic(
        self,
        topic: str,
        articles: list[dict[str, Any]],
    ) -> str:
        """Generate a concise summary for one topic."""
        articles_text = "\n".join(
            f"- {article['title']}: {article['reasoning']}" for article in articles
        )

        prompt = f"""Summarize these {topic} articles into 2-3 sentences for a daily digest:

{articles_text}

Focus on the main themes and key developments. Be concise and informative."""

        return self._call_llm(prompt).strip()

    async def _save_result(
        self,
        result: dict[str, Any],
        output_path: str,
    ) -> None:
        """Save the topic summaries as a Markdown digest."""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        lines = [
            "# AI/ML Daily Digest - Summary",
            "",
            f"**Total Articles:** {result['total_articles']}",
            "",
        ]

        for topic, summary in result["summaries"].items():
            article_count = len(result["topics"][topic])

            lines.extend(
                [
                    f"## {topic} ({article_count} articles)",
                    "",
                    summary,
                    "",
                    "---",
                    "",
                ]
            )

        output_file.write_text("\n".join(lines), encoding="utf-8")
        print(f"💾 Saved summary to {output_file}")


if __name__ == "__main__":
    asyncio.run(
        SummarizerAgent().execute(
            input_path="data/context/filtered_articles.md",
            output_path="data/context/summary.md",
        )
    )
