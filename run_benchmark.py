import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from analyst_graph import plan_with_graph
from analyst_v2 import AnalystV2
from benchmark_cases import BENCHMARK_CASES
from evaluation import evaluate_cases
from gemini_provider import GeminiSQLProvider

PROJECT_ROOT = Path(__file__).resolve().parent
SAMPLE_DATASET = (
    PROJECT_ROOT / "sample_data" / "sales_data.csv"
)


def make_reference_generator(cases):
    """Create a deterministic reference-query generator."""

    lookup = {
        case.question: case.reference_sql
        for case in cases
    }

    return lookup.__getitem__


def make_live_generator(
    analyst,
    planning_records,
    max_attempts=3,
):
    """Generate SQL using Gemini and the LangGraph workflow."""

    def generate(question):
        result = plan_with_graph(
            analyst,
            question,
            max_attempts=max_attempts,
        )

        planning_records[question] = {
            "attempts": result.get("attempts", 0),
            "status": result.get("status"),
            "error": result.get("error"),
        }

        if result["status"] != "approved_for_review":
            raise ValueError(
                result.get("error")
                or "Generated SQL failed validation."
            )

        return result["validated_sql"]

    return generate


def main():
    parser = argparse.ArgumentParser(
        description="AI Data Analyst evaluation benchmark"
    )

    parser.add_argument(
        "--mode",
        choices=["reference", "live"],
        default="reference",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=len(BENCHMARK_CASES),
    )

    parser.add_argument(
        "--max-attempts",
        type=int,
        default=3,
    )

    parser.add_argument(
        "--approve-benchmark",
        action="store_true",
        help="Approve validated SQL on the demo dataset.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=None,
    )

    args = parser.parse_args()

    if not 1 <= args.limit <= len(BENCHMARK_CASES):
        parser.error("Invalid number of benchmark questions.")

    if not 1 <= args.max_attempts <= 3:
        parser.error("Max attempts must be between 1 and 3.")

    if args.mode == "live" and not args.approve_benchmark:
        parser.error(
            "Live evaluation requires --approve-benchmark."
        )

    cases = BENCHMARK_CASES[:args.limit]
    planning_records = {}

    output = args.output or (
        PROJECT_ROOT
        / "reports"
        / f"benchmark_{args.mode}.json"
    )

    if args.mode == "live":
        provider = GeminiSQLProvider()
        analyst = AnalystV2(
            sql_generator=provider.generate_sql
        )

        generate_sql = make_live_generator(
            analyst,
            planning_records,
            max_attempts=args.max_attempts,
        )

    else:
        analyst = AnalystV2(
            sql_generator=lambda question, schema: (
                "SELECT COUNT(*) FROM data"
            )
        )

        generate_sql = make_reference_generator(cases)

    try:
        analyst.load_dataset(str(SAMPLE_DATASET))

        print("\nAI DATA ANALYST BENCHMARK")
        print("=" * 50)
        print(f"Mode: {args.mode}")
        print(f"Dataset: {SAMPLE_DATASET.name}")
        print(f"Questions: {len(cases)}")
        print("-" * 50)

        started = perf_counter()

        report = evaluate_cases(
            cases,
            generate_sql,
            analyst.execute,
        )

        runtime = perf_counter() - started

        report["metadata"] = {
            "mode": args.mode,
            "provider": (
                "Gemini"
                if args.mode == "live"
                else "Reference SQL lookup"
            ),
            "dataset": SAMPLE_DATASET.name,
            "dataset_sha256": hashlib.sha256(
                SAMPLE_DATASET.read_bytes()
            ).hexdigest(),
            "timestamp_utc": datetime.now(
                UTC
            ).isoformat(),
            "total_runtime_seconds": round(
                runtime,
                2,
            ),
            "max_planning_attempts": args.max_attempts,
        }

        report["planning_records"] = planning_records

        summary = report["summary"]

        print("\nBENCHMARK SUMMARY")
        print("=" * 50)

        print(
            f"Total questions: "
            f"{summary['total_questions']}"
        )

        print(f"Correct: {summary['correct']}")
        print(f"Incorrect: {summary['incorrect']}")
        print(f"Failed: {summary['failed']}")

        print(
            f"Execution accuracy: "
            f"{summary['execution_accuracy']}%"
        )

        print(
            f"Execution success rate: "
            f"{summary['execution_success_rate']}%"
        )

        print(
            f"Mean latency: "
            f"{summary['mean_latency_ms']} ms"
        )

        print(
            f"Median latency: "
            f"{summary['median_latency_ms']} ms"
        )

        print(f"Total runtime: {runtime:.2f} seconds")

        print("\nCATEGORY PERFORMANCE")

        for category, metrics in (
            summary["category_metrics"].items()
        ):
            print(
                f"{category}: "
                f"{metrics['correct']}/{metrics['total']} "
                f"({metrics['accuracy']}%)"
            )

        output.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        output.write_text(
            json.dumps(
                report,
                indent=2,
                default=str,
            ),
            encoding="utf-8",
        )

        print(f"\nReport saved to: {output}")

        return 0

    finally:
        analyst.close()


if __name__ == "__main__":
    raise SystemExit(main())