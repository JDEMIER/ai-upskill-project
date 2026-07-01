"""Tests for the news-filter evaluation framework."""

import json
from unittest.mock import Mock, patch

import pytest

from src.agents.base_agent import BaseAgent
from src.evaluation.evaluator import FilterEvaluator


@pytest.mark.asyncio
async def test_evaluator_calculates_metrics_and_saves_report(tmp_path):
    """Evaluator should calculate accuracy, precision, recall, and F1."""
    dataset_path = tmp_path / "golden_dataset.json"
    report_path = tmp_path / "evaluation_report.md"

    dataset_path.write_text(
        json.dumps(
            {
                "test_cases": [
                    {
                        "id": 1,
                        "title": "Relevant AI article",
                        "summary": "An LLM research update.",
                        "expected_relevant": True,
                    },
                    {
                        "id": 2,
                        "title": "Non-AI article",
                        "summary": "A gardening update.",
                        "expected_relevant": False,
                    },
                    {
                        "id": 3,
                        "title": "Missed AI article",
                        "summary": "A neural network result.",
                        "expected_relevant": True,
                    },
                    {
                        "id": 4,
                        "title": "False positive article",
                        "summary": "A database release.",
                        "expected_relevant": False,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    with patch.object(BaseAgent, "_configure_model"):
        evaluator = FilterEvaluator(
            str(dataset_path),
            request_delay_seconds=0,
        )

    evaluator.agent._judge_relevance = Mock(
        side_effect=[
            {
                "relevant": True,
                "relevance_score": 9,
                "reasoning": "AI research.",
                "key_topics": ["LLMs"],
            },
            {
                "relevant": False,
                "relevance_score": 1,
                "reasoning": "Not AI.",
                "key_topics": [],
            },
            {
                "relevant": False,
                "relevance_score": 4,
                "reasoning": "Incorrectly missed.",
                "key_topics": [],
            },
            {
                "relevant": True,
                "relevance_score": 8,
                "reasoning": "Incorrectly included.",
                "key_topics": ["Databases"],
            },
        ]
    )

    evaluation = await evaluator.evaluate()
    metrics = evaluation["metrics"]

    assert metrics["accuracy"] == 0.5
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == 0.5
    assert metrics["f1_score"] == 0.5
    assert metrics["correct"] == 2
    assert metrics["total"] == 4

    await evaluator.save_report(evaluation, str(report_path))

    report = report_path.read_text(encoding="utf-8")
    assert "# News Filter Agent - Evaluation Report" in report
    assert "**Accuracy:** 50.0%" in report
    assert "**F1 Score:** 0.500" in report
