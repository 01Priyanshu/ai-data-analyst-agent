from unittest.mock import MagicMock, patch

import pytest

from benchmark_cases import BENCHMARK_CASES
from run_benchmark import (
    make_live_generator,
    make_reference_generator,
)


def test_reference_generator():
    generator = make_reference_generator(
        BENCHMARK_CASES
    )

    case = BENCHMARK_CASES[0]

    assert (
        generator(case.question)
        == case.reference_sql
    )


def test_unknown_reference_question():
    generator = make_reference_generator(
        BENCHMARK_CASES
    )

    with pytest.raises(KeyError):
        generator("Unknown benchmark question")


def test_successful_live_generation():
    analyst = MagicMock()
    records = {}

    with patch(
        "run_benchmark.plan_with_graph"
    ) as plan:
        plan.return_value = {
            "validated_sql": (
                "SELECT COUNT(*) FROM data"
            ),
            "status": "approved_for_review",
            "attempts": 1,
            "error": "",
        }

        generator = make_live_generator(
            analyst,
            records,
        )

        question = "How many records?"
        sql = generator(question)

        assert sql == "SELECT COUNT(*) FROM data"
        assert records[question]["attempts"] == 1

        plan.assert_called_once_with(
            analyst,
            question,
            max_attempts=3,
        )


def test_rejected_live_generation():
    analyst = MagicMock()
    records = {}

    with patch(
        "run_benchmark.plan_with_graph"
    ) as plan:
        plan.return_value = {
            "validated_sql": "",
            "status": "rejected",
            "attempts": 3,
            "error": "Unsafe SQL",
        }

        generator = make_live_generator(
            analyst,
            records,
        )

        with pytest.raises(
            ValueError,
            match="Unsafe SQL",
        ):
            generator("Delete all records")

        assert (
            records["Delete all records"]["status"]
            == "rejected"
        )