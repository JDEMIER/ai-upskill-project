"""News filter agent with tool use."""

import json
from typing import Any

from src.agents.news_filter_agent import NewsFilterAgent
from src.tools.calculator import calculator
from src.tools.web_search import web_search


class EnhancedFilterAgent(NewsFilterAgent):
    """
    Filter agent that can use tools.

    Extends NewsFilterAgent with calculator and search.
    """

    def __init__(self):
        super().__init__()

        # Tools available to Gemini during relevance evaluation.
        self.tools = [calculator, web_search]

    def _judge_relevance(self, article: dict[str, Any]) -> dict[str, Any]:
        """
        Judge relevance with tool access.

        The model can call calculator or web_search when needed.
        """
        prompt = f"""You are an AI/ML news analyst with access to tools.

Article:
Title: {article["title"]}
Summary: {article["summary"]}

Judge whether this article is relevant to AI/ML.

You can use:
- calculator: for arithmetic calculations
- web_search: to verify claims or obtain context

Output ONLY valid JSON:
{{
  "relevant": true or false,
  "relevance_score": 1-10,
  "reasoning": "brief explanation; mention tool use when applicable",
  "key_topics": ["topic1", "topic2"]
}}

Your JSON response:"""

        try:
            response = self._call_llm_with_tools(prompt)

            json_text = response

            if "```json" in response:
                json_text = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_text = response.split("```")[1].split("```")[0]

            judgment = json.loads(json_text.strip())

            assert "relevant" in judgment
            assert "relevance_score" in judgment
            assert "reasoning" in judgment

            return judgment

        except Exception as error:
            print(f"      ⚠️ Error: {error}")

            return {
                "relevant": False,
                "relevance_score": 0,
                "reasoning": f"Error: {error}",
                "key_topics": [],
            }
