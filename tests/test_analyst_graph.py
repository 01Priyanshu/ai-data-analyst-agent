import pytest

from analyst_graph import plan_with_graph
from analyst_v2 import AnalystV2


@pytest.fixture
def dataset(tmp_path):
    path = tmp_path / "sales.csv"

    path.write_text(
        "region,revenue\n"
        "East,100\n"
        "West,200\n"
        "East,300\n",
        encoding="utf-8",
    )

    return path


def test_successful_first_attempt(dataset):
    analyst = AnalystV2(
        lambda question, schema:
        "SELECT SUM(revenue) AS total FROM data"
    )

    try:
        analyst.load_dataset(dataset)

        result = plan_with_graph(
            analyst,
            "What is the total revenue?",
        )

        assert result["attempts"] == 1
        assert result["status"] == "approved_for_review"

        evidence = analyst.execute(
            result["validated_sql"]
        )

        assert evidence["data"][0]["total"] == 600

    finally:
        analyst.close()


def test_query_correction(dataset):
    responses = iter(
        [
            "SELECT * FROM unknown_table",
            "SELECT SUM(revenue) AS total FROM data",
        ]
    )

    analyst = AnalystV2(
        lambda question, schema: next(responses)
    )

    try:
        analyst.load_dataset(dataset)

        result = plan_with_graph(
            analyst,
            "What is the total revenue?",
        )

        assert result["attempts"] == 2
        assert result["status"] == "approved_for_review"

    finally:
        analyst.close()


def test_retry_limit(dataset):
    analyst = AnalystV2(
        lambda question, schema: "DELETE FROM data"
    )

    try:
        analyst.load_dataset(dataset)

        result = plan_with_graph(
            analyst,
            "Test invalid query",
            max_attempts=3,
        )

        assert result["attempts"] == 3
        assert result["status"] == "rejected"
        assert result["validated_sql"] == ""

        result_df = analyst.engine.query(
            "SELECT COUNT(*) AS total FROM data"
        )

        assert result_df.iloc[0]["total"] == 3

    finally:
        analyst.close()