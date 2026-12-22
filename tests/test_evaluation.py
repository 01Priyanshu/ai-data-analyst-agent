from benchmark_cases import BENCHMARK_CASES, BenchmarkCase
from evaluation import (
    compare_results,
    evaluate_cases,
    summarize_evaluation,
    values_match,
)


def test_benchmark_cases():
    assert len(BENCHMARK_CASES) == 20

    identifiers = [
        case.case_id
        for case in BENCHMARK_CASES
    ]

    assert len(set(identifiers)) == 20


def test_numeric_tolerance():
    assert values_match(100.000001, 100.0)
    assert values_match(100.001, 100.0)
    assert not values_match(100.5, 100.0)
    assert not values_match(None, 100.0)


def test_equivalent_column_aliases():
    expected = {
        "columns": ["total"],
        "data": [{"total": 1000.0}],
    }

    actual = {
        "columns": ["total_revenue"],
        "data": [{"total_revenue": 1000.0}],
    }

    assert compare_results(expected, actual)


def test_unordered_results():
    expected = {
        "columns": ["Region", "Revenue"],
        "data": [
            {"Region": "North", "Revenue": 100},
            {"Region": "South", "Revenue": 200},
        ],
    }

    actual = {
        "columns": ["Region", "Revenue"],
        "data": [
            {"Region": "South", "Revenue": 200},
            {"Region": "North", "Revenue": 100},
        ],
    }

    assert compare_results(expected, actual)
    assert not compare_results(
        expected,
        actual,
        ordered=True,
    )


def test_incorrect_results():
    expected = {
        "columns": ["total"],
        "data": [{"total": 100}],
    }

    actual = {
        "columns": ["total"],
        "data": [{"total": 200}],
    }

    assert not compare_results(expected, actual)


def test_missing_rows():
    expected = {
        "columns": ["Region"],
        "data": [
            {"Region": "North"},
            {"Region": "South"},
        ],
    }

    actual = {
        "columns": ["Region"],
        "data": [
            {"Region": "North"},
        ],
    }

    assert not compare_results(expected, actual)


def test_duplicate_rows():
    expected = {
        "columns": ["value"],
        "data": [
            {"value": 1},
            {"value": 1},
        ],
    }

    actual = {
        "columns": ["value"],
        "data": [
            {"value": 1},
            {"value": 2},
        ],
    }

    assert not compare_results(expected, actual)


def test_evaluation_metrics():
    results = [
        {
            "category": "aggregation",
            "status": "correct",
            "latency_ms": 100,
        },
        {
            "category": "aggregation",
            "status": "incorrect",
            "latency_ms": 200,
        },
        {
            "category": "ranking",
            "status": "error",
            "latency_ms": 300,
        },
    ]

    summary = summarize_evaluation(results)

    assert summary["total_questions"] == 3
    assert summary["correct"] == 1
    assert summary["incorrect"] == 1
    assert summary["failed"] == 1
    assert summary["execution_accuracy"] == 33.33
    assert summary["execution_success_rate"] == 66.67
    assert summary["mean_latency_ms"] == 200.0


def test_empty_evaluation():
    summary = summarize_evaluation([])

    assert summary["total_questions"] == 0
    assert summary["execution_accuracy"] == 0.0


def test_end_to_end_evaluation():
    cases = [
        BenchmarkCase(
            "Q01",
            "aggregation",
            "How many records?",
            "SELECT COUNT(*) FROM data",
        )
    ]

    def generate_sql(question):
        return "SELECT COUNT(*) FROM data"

    def execute_sql(query):
        return {
            "columns": ["count"],
            "data": [{"count": 98}],
        }

    report = evaluate_cases(
        cases,
        generate_sql,
        execute_sql,
    )

    assert report["summary"]["correct"] == 1
    assert report["summary"]["execution_accuracy"] == 100.0


def test_evaluation_handles_generation_error():
    cases = [
        BenchmarkCase(
            "Q01",
            "aggregation",
            "How many records?",
            "SELECT COUNT(*) FROM data",
        )
    ]

    def generate_sql(question):
        raise RuntimeError("Provider unavailable")

    def execute_sql(query):
        return {
            "columns": ["count"],
            "data": [{"count": 98}],
        }

    report = evaluate_cases(
        cases,
        generate_sql,
        execute_sql,
    )

    assert report["summary"]["failed"] == 1
    assert report["summary"]["execution_accuracy"] == 0.0
    assert report["results"][0]["status"] == "error"