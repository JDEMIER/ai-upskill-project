"""Agent that filters AI-relevant articles."""

import asyncio
import json
import re
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent


class NewsFilterAgent(BaseAgent):
    """
    Filters articles for AI/ML relevance.

    Reads articles from Markdown, uses an LLM to judge relevance,
    and saves only successfully classified relevant articles.
    """

    def __init__(
        self,
        request_delay_seconds: float = 13.0,
        max_attempts: int = 3,
        retry_delay_seconds: float = 20.0,
    ) -> None:
        """
        Initialize the filter agent.

        Args:
            request_delay_seconds: Delay between article classifications.
                The default respects Gemini's 5 requests/minute free-tier limit.
            max_attempts: Maximum attempts to classify one article.
            retry_delay_seconds: Base wait time before a retry.
        """
        super().__init__()
        self.relevance_threshold = 6
        self.request_delay_seconds = request_delay_seconds
        self.max_attempts = max_attempts
        self.retry_delay_seconds = retry_delay_seconds

    async def _load_context(self, input_path: str) -> dict[str, Any]:
        """Load articles from a Markdown file."""
        print(f"📖 Loading articles from {input_path}")

        content = Path(input_path).read_text(encoding="utf-8")
        articles = self._parse_markdown(content)

        print(f"   Found {len(articles)} articles")
        return {"articles": articles}

    def _parse_markdown(self, content: str) -> list[dict[str, Any]]:
        """Parse Markdown content to extract article fields."""
        articles: list[dict[str, Any]] = []

        for section in content.split("---"):
            if "##" not in section:
                continue

            title_match = re.search(r"## (.+)", section)
            if not title_match:
                continue

            title = title_match.group(1).strip()

            url_match = re.search(r"\*\*URL:\*\* (.+)", section)
            url = url_match.group(1).strip() if url_match else ""

            lines = [
                line
                for line in section.split("\n")
                if line.strip() and not line.startswith("**")
            ]
            summary = lines[-1] if lines else ""

            articles.append(
                {
                    "title": title,
                    "url": url,
                    "summary": summary,
                }
            )

        return articles

    async def _process(self, context: dict[str, Any]) -> dict[str, Any]:
        """Filter articles with paced and retried LLM classifications."""
        articles = context["articles"]
        print(f"🔍 Filtering {len(articles)} articles...")

        filtered_articles: list[dict[str, Any]] = []
        failed_articles: list[dict[str, Any]] = []
        consecutive_provider_failures = 0
        successful_judgments = 0

        for index, article in enumerate(articles):
            print(f"   [{index + 1}/{len(articles)}] {article['title'][:50]}...")

            if index > 0 and self.request_delay_seconds > 0:
                print(
                    "      ⏳ Waiting "
                    f"{self.request_delay_seconds:.0f} seconds "
                    "to respect Gemini rate limits..."
                )
                await asyncio.sleep(self.request_delay_seconds)

            judgment = await self._judge_relevance_with_retries(article)

            if self._provider_failed(judgment):
                consecutive_provider_failures += 1
                failed_articles.append(
                    {
                        **article,
                        "error": judgment["reasoning"],
                    }
                )

                print("      ⚠️ Provider error — article was not classified.")

                if consecutive_provider_failures >= 3:
                    raise RuntimeError(
                        "NewsFilterAgent stopped after three consecutive "
                        "Gemini/provider failures. No newsletter was generated "
                        "from incomplete filtering results."
                    )

                continue

            successful_judgments += 1
            consecutive_provider_failures = 0

            if (
                judgment["relevant"]
                and judgment["relevance_score"] >= self.relevance_threshold
            ):
                filtered_articles.append(
                    {
                        **article,
                        "relevance_score": judgment["relevance_score"],
                        "reasoning": judgment["reasoning"],
                        "key_topics": judgment.get("key_topics", []),
                    }
                )
                print("      ✅ Relevant " f"(score: {judgment['relevance_score']})")
            else:
                print(
                    "      ❌ Not relevant " f"(score: {judgment['relevance_score']})"
                )

        if articles and successful_judgments == 0:
            raise RuntimeError(
                "NewsFilterAgent could not classify any articles because all "
                "Gemini requests failed. No newsletter was generated."
            )

        print("\n📊 Filtered: " f"{len(filtered_articles)}/{len(articles)} articles")
        print(f"⚠️ Provider failures: {len(failed_articles)}")

        return {
            "filtered_articles": filtered_articles,
            "failed_articles": failed_articles,
            "total_input": len(articles),
            "total_output": len(filtered_articles),
            "provider_failures": len(failed_articles),
        }

    async def _judge_relevance_with_retries(
        self,
        article: dict[str, Any],
    ) -> dict[str, Any]:
        """Classify one article, retrying temporary provider failures."""
        last_judgment: dict[str, Any] = {}

        for attempt in range(1, self.max_attempts + 1):
            judgment = await asyncio.to_thread(
                self._judge_relevance,
                article,
            )
            last_judgment = judgment

            if not self._provider_failed(judgment):
                return judgment

            if attempt < self.max_attempts:
                wait_seconds = self.retry_delay_seconds * attempt
                print(
                    "      ⏳ Provider request failed. Retrying "
                    f"({attempt + 1}/{self.max_attempts}) after "
                    f"{wait_seconds:.0f} seconds..."
                )
                await asyncio.sleep(wait_seconds)

        return last_judgment

    @staticmethod
    def _provider_failed(judgment: dict[str, Any]) -> bool:
        """Return whether a judgment represents a provider failure."""
        reasoning = str(judgment.get("reasoning", ""))
        return reasoning.startswith("Failed to judge:")

    def _judge_relevance(
        self,
        article: dict[str, Any],
    ) -> dict[str, Any]:
        """Use Gemini to judge whether an article is AI/ML relevant."""
        prompt = f"""You are an expert AI/ML news analyst. Judge if this article is relevant to AI/ML.

Article:
Title: {article["title"]}
Summary: {article["summary"]}

Relevant topics include: Machine Learning, LLMs, Neural Networks, Computer Vision, NLP, AI Research, AI Applications, Deep Learning, Transformers, GPT, Stable Diffusion, AI Ethics, AI Safety.

Output ONLY valid JSON with this exact format:
{{
  "relevant": true or false,
  "relevance_score": 1-10,
  "reasoning": "brief explanation",
  "key_topics": ["topic1", "topic2"]
}}

Examples:
- "GPT-4 Released" -> {{"relevant": true, "relevance_score": 10, "reasoning": "Major LLM release", "key_topics": ["LLM", "GPT"]}}
- "New JavaScript Framework" -> {{"relevant": false, "relevance_score": 1, "reasoning": "Web development, not AI", "key_topics": []}}

Your JSON response:"""

        try:
            response = self._call_llm(prompt)
            json_text = response

            if "```json" in response:
                json_text = response.split("```json", maxsplit=1)[1].split(
                    "```",
                    maxsplit=1,
                )[0]
            elif "```" in response:
                json_text = response.split("```", maxsplit=1)[1].split(
                    "```",
                    maxsplit=1,
                )[0]

            judgment = json.loads(json_text.strip())

            required_fields = {
                "relevant",
                "relevance_score",
                "reasoning",
            }
            missing_fields = required_fields - judgment.keys()

            if missing_fields:
                raise ValueError(
                    f"Missing required JSON fields: {sorted(missing_fields)}"
                )

            return judgment

        except Exception as error:
            print(f"      ⚠️ Failed to parse LLM response: {error}")

            return {
                "relevant": False,
                "relevance_score": 0,
                "reasoning": f"Failed to judge: {error}",
                "key_topics": [],
            }

    async def _save_result(
        self,
        result: dict[str, Any],
        output_path: str,
    ) -> None:
        """Save filtered and unclassified articles to Markdown."""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        filtered_articles = result["filtered_articles"]
        failed_articles = result["failed_articles"]
        total_input = result["total_input"]

        filter_rate = len(filtered_articles) / total_input * 100 if total_input else 0.0

        with output_file.open("w", encoding="utf-8") as file:
            file.write("# Filtered AI/ML Articles\n\n")
            file.write(f"**Total Input:** {total_input}\n")
            file.write(f"**Total Output:** {len(filtered_articles)}\n")
            file.write(f"**Filter Rate:** {filter_rate:.1f}%\n")
            file.write(
                f"**Provider Failures:** {len(failed_articles)} "
                "(not classified as irrelevant)\n\n"
            )
            file.write("---\n\n")

            for article in filtered_articles:
                file.write(f"## {article['title']}\n\n")
                file.write(f"**URL:** {article['url']}\n")
                file.write("**Relevance Score:** " f"{article['relevance_score']}/10\n")
                file.write(f"**Reasoning:** {article['reasoning']}\n")
                file.write("**Key Topics:** " f"{', '.join(article['key_topics'])}\n\n")
                file.write(f"{article['summary']}\n\n")
                file.write("---\n\n")

            if failed_articles:
                file.write("# Unclassified Articles\n\n")
                file.write(
                    "The following articles were not classified because "
                    "the LLM provider failed after retries.\n\n"
                )

                for article in failed_articles:
                    file.write(f"## {article['title']}\n\n")
                    file.write(f"**URL:** {article['url']}\n")
                    file.write(f"**Error:** {article['error']}\n\n")
                    file.write("---\n\n")

        print(
            f"💾 Saved {len(filtered_articles)} filtered articles " f"to {output_file}"
        )
