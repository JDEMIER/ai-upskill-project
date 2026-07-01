"""Evaluation framework for the news filtering agent."""

import asyncio
import json
from pathlib import Path
from typing import Any

from src.agents.news_filter_agent import NewsFilterAgent


class FilterEvaluator:
    """
    Evaluate the news filtering agent.

    Metrics:
    - Accuracy
    - Precision
    - Recall
    - F1 score

    Temporary Gemini/provider failures are reported separately and excluded
    from classification-quality metrics.
    """

    def __init__(
        self,
        golden_dataset_path: str,
        request_delay_seconds: float = 13.0,
    ) -> None:
        """
        Initialize the evaluator.

        Args:
            golden_dataset_path: Path to the labeled evaluation dataset.
            request_delay_seconds: Delay between Gemini calls. The default
                respects the free-tier limit of approximately 5 requests/minute.
        """
        self.golden_dataset_path = Path(golden_dataset_path)
        self.agent = NewsFilterAgent()
        self.relevance_threshold = 6
        self.request_delay_seconds = request_delay_seconds

    async def evaluate(self) -> dict[str, Any]:
        """Run the agent against every case in the golden dataset."""
        dataset = json.loads(self.golden_dataset_path.read_text(encoding="utf-8-sig"))

        test_cases = dataset["test_cases"]
        print(f"📊 Evaluating on {len(test_cases)} test cases...")

        results: list[dict[str, Any]] = []

        for index, test_case in enumerate(test_cases):
            print(
                f"   [{test_case['id']}/{len(test_cases)}] "
                f"{test_case['title'][:50]}..."
            )

            if index > 0 and self.request_delay_seconds > 0:
                print(
                    "      ⏳ Waiting "
                    f"{self.request_delay_seconds:.0f} seconds "
                    "to respect Gemini rate limits..."
                )
                await asyncio.sleep(self.request_delay_seconds)

            judgment = self.agent._judge_relevance(
                {
                    "title": test_case["title"],
                    "summary": test_case["summary"],
                }
            )

            provider_failed = judgment["reasoning"].startswith("Failed to judge:")

            predicted_relevant = (
                judgment["relevant"]
                and judgment["relevance_score"] >= self.relevance_threshold
            )
            expected_relevant = test_case["expected_relevant"]

            correct: bool | None
            if provider_failed:
                correct = None
            else:
                correct = predicted_relevant == expected_relevant

            results.append(
                {
                    "test_case_id": test_case["id"],
                    "title": test_case["title"],
                    "expected": expected_relevant,
                    "predicted": predicted_relevant,
                    "correct": correct,
                    "score": judgment["relevance_score"],
                    "reasoning": judgment["reasoning"],
                    "provider_failed": provider_failed,
                }
            )

            if provider_failed:
                status = "⚠️ PROVIDER ERROR"
            elif correct:
                status = "✅"
            else:
                status = "❌"

            print(
                f"      {status} Expected: {expected_relevant}, "
                f"Predicted: {predicted_relevant}"
            )

        metrics = self._calculate_metrics(results)

        return {
            "results": results,
            "metrics": metrics,
            "test_cases": len(test_cases),
        }

    @staticmethod
    def _calculate_metrics(
        results: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculate metrics excluding temporary provider failures."""
        evaluated_results = [
            result for result in results if not result.get("provider_failed", False)
        ]

        provider_failures = len(results) - len(evaluated_results)

        if not evaluated_results:
            return {
                "accuracy": 0.0,
                "precision": 0.0,
                "recall": 0.0,
                "f1_score": 0.0,
                "correct": 0,
                "total": 0,
                "attempted_total": len(results),
                "provider_failures": provider_failures,
            }

        correct = sum(1 for result in evaluated_results if result["correct"])
        accuracy = correct / len(evaluated_results)

        true_positives = sum(
            1
            for result in evaluated_results
            if result["expected"] and result["predicted"]
        )
        false_positives = sum(
            1
            for result in evaluated_results
            if not result["expected"] and result["predicted"]
        )
        false_negatives = sum(
            1
            for result in evaluated_results
            if result["expected"] and not result["predicted"]
        )

        precision = (
            true_positives / (true_positives + false_positives)
            if true_positives + false_positives > 0
            else 0.0
        )
        recall = (
            true_positives / (true_positives + false_negatives)
            if true_positives + false_negatives > 0
            else 0.0
        )
        f1_score = (
            2 * precision * recall / (precision + recall)
            if precision + recall > 0
            else 0.0
        )

        return {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1_score": f1_score,
            "correct": correct,
            "total": len(evaluated_results),
            "attempted_total": len(results),
            "provider_failures": provider_failures,
        }

    async def save_report(
        self,
        evaluation: dict[str, Any],
        output_path: str,
    ) -> None:
        """Save evaluation results as a Markdown report."""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        metrics = evaluation["metrics"]

        lines = [
            "# News Filter Agent - Evaluation Report",
            "",
            "## Overall Metrics",
            "",
            f"- **Accuracy:** {metrics['accuracy']:.1%}",
            f"- **Precision:** {metrics['precision']:.1%}",
            f"- **Recall:** {metrics['recall']:.1%}",
            f"- **F1 Score:** {metrics['f1_score']:.3f}",
            (
                "- **Evaluated Test Cases:** "
                f"{metrics['correct']}/{metrics['total']} correct"
            ),
            f"- **Attempted Cases:** {metrics['attempted_total']}",
            ("- **Provider Failures Excluded:** " f"{metrics['provider_failures']}"),
            "",
            "## Test Results",
            "",
        ]

        for result in evaluation["results"]:
            if result.get("provider_failed", False):
                status = "⚠️ PROVIDER ERROR"
            elif result["correct"]:
                status = "✅ PASS"
            else:
                status = "❌ FAIL"

            lines.extend(
                [
                    f"### [{result['test_case_id']}] {status}",
                    "",
                    f"**Title:** {result['title']}",
                    "",
                    (
                        "- Expected: "
                        f"{'Relevant' if result['expected'] else 'Not Relevant'}"
                    ),
                    (
                        "- Predicted: "
                        f"{'Relevant' if result['predicted'] else 'Not Relevant'} "
                        f"(score: {result['score']})"
                    ),
                    f"- Reasoning: {result['reasoning']}",
                    "",
                    "---",
                    "",
                ]
            )

        output_file.write_text("\n".join(lines), encoding="utf-8")
        print(f"💾 Evaluation report saved to {output_file}")


async def run_evaluation() -> None:
    """Run evaluation and save its report."""
    print("=" * 60)
    print("  News Filter Agent Evaluation")
    print("=" * 60)

    evaluator = FilterEvaluator("data/evaluation/golden_dataset.json")
    evaluation = await evaluator.evaluate()

    metrics = evaluation["metrics"]

    print("\n📊 Results:")
    print(f"   Accuracy:  {metrics['accuracy']:.1%}")
    print(f"   Precision: {metrics['precision']:.1%}")
    print(f"   Recall:    {metrics['recall']:.1%}")
    print(f"   F1 Score:  {metrics['f1_score']:.3f}")
    print(f"   Evaluated: {metrics['total']}/{metrics['attempted_total']}")
    print(f"   Provider failures: {metrics['provider_failures']}")

    await evaluator.save_report(
        evaluation,
        "data/evaluation/evaluation_report.md",
    )

    print("\n✅ Evaluation complete!")
    print("   Report: data/evaluation/evaluation_report.md")


if __name__ == "__main__":
    asyncio.run(run_evaluation())
