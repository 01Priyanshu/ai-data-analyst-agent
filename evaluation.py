import math
from collections import defaultdict
from statistics import mean, median
from time import perf_counter


def values_match(left, right):
    """Compare numerical and categorical result values."""

    if left is None or right is None:
        return left is right

    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right

    if isinstance(left, (int, float)) and isinstance(
        right, (int, float)
    ):
        if not math.isfinite(left) or not math.isfinite(right):
            return False

        return math.isclose(
            left,
            right,
            rel_tol=1e-9,
            abs_tol=0.005,
        )

    return left == right


def rows_match(left, right):
    """Compare two rows by position."""

    if len(left) != len(right):
        return False

    return all(
        values_match(a, b)
        for a, b in zip(left, right, strict=True)
    )


def extract_rows(result):
    """Extract ordered values from verified query evidence."""

    columns = result["columns"]
    records = result["data"]

    return [
        tuple(record[column] for column in columns)
        for record in records
    ]


def compare_results(expected, actual, ordered=False):
    """Compare executed results while ignoring column aliases."""

    if len(expected["columns"]) != len(actual["columns"]):
        return False

    expected_rows = extract_rows(expected)
    actual_rows = extract_rows(actual)

    if len(expected_rows) != len(actual_rows):
        return False

    if ordered:
        return all(
            rows_match(left, right)
            for left, right in zip(
                expected_rows,
                actual_rows,
                strict=True,
            )
        )

    unmatched = list(actual_rows)

    for expected_row in expected_rows:
        for index, actual_row in enumerate(unmatched):
            if rows_match(expected_row, actual_row):
                unmatched.pop(index)
                break
        else:
            return False

    return not unmatched


def summarize_evaluation(results):
    """Calculate overall and category-level benchmark metrics."""

    total = len(results)

    correct = sum(
        result["status"] == "correct"
        for result in results
    )

    incorrect = sum(
        result["status"] == "incorrect"
        for result in results
    )

    failed = sum(
        result["status"] == "error"
        for result in results
    )

    latencies = [
        result["latency_ms"]
        for result in results
    ]

    categories = defaultdict(list)

    for result in results:
        categories[result["category"]].append(result)

    category_metrics = {}

    for category, items in categories.items():
        category_correct = sum(
            item["status"] == "correct"
            for item in items
        )

        category_metrics[category] = {
            "total": len(items),
            "correct": category_correct,
            "accuracy": round(
                category_correct / len(items) * 100,
                2,
            ),
        }

    return {
        "total_questions": total,
        "correct": correct,
        "incorrect": incorrect,
        "failed": failed,
        "execution_accuracy": round(
            correct / total * 100,
            2,
        ) if total else 0.0,
        "execution_success_rate": round(
            (total - failed) / total * 100,
            2,
        ) if total else 0.0,
        "mean_latency_ms": round(
            mean(latencies),
            2,
        ) if latencies else 0.0,
        "median_latency_ms": round(
            median(latencies),
            2,
        ) if latencies else 0.0,
        "category_metrics": category_metrics,
    }


def evaluate_cases(cases, generate_sql, execute_sql):
    """Evaluate a SQL generator against reference queries."""

    results = []

    for case in cases:
        expected = execute_sql(case.reference_sql)

        if "error" in expected:
            raise ValueError(
                f"Invalid reference query: {case.case_id}"
            )

        started = perf_counter()
        generated_sql = None

        try:
            generated_sql = generate_sql(case.question)
            actual = execute_sql(generated_sql)

            if "error" in actual:
                raise ValueError(actual["error"])

            correct = compare_results(
                expected,
                actual,
                ordered=case.ordered,
            )

            status = "correct" if correct else "incorrect"
            error = None

        except Exception as exc:  # noqa: BLE001
            # Record individual evaluation failures.
            # Continue evaluating the remaining questions.
            status = "error"
            actual = None
            error = str(exc)

        latency_ms = (
            perf_counter() - started
        ) * 1000

        results.append({
            "case_id": case.case_id,
            "category": case.category,
            "question": case.question,
            "reference_sql": case.reference_sql.strip(),
            "generated_sql": generated_sql,
            "status": status,
            "latency_ms": round(latency_ms, 2),
            "expected": expected,
            "actual": actual,
            "error": error,
        })

        print(
            f"{case.case_id}: "
            f"{status.upper()} "
            f"({latency_ms:.2f} ms)"
        )

    return {
        "summary": summarize_evaluation(results),
        "results": results,
    }