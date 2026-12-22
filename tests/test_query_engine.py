import pandas as pd
import pytest

from query_engine import QueryEngine


@pytest.fixture
def engine():
    query_engine = QueryEngine()

    df = pd.DataFrame(
        {
            "region": ["East", "West", "East"],
            "revenue": [100, 200, 300],
        }
    )

    query_engine.load_dataframe(df)

    yield query_engine

    query_engine.close()


def test_row_count(engine):
    result = engine.query(
        "SELECT COUNT(*) AS total FROM data"
    )

    assert result.iloc[0]["total"] == 3


def test_total_revenue(engine):
    result = engine.query(
        "SELECT SUM(revenue) AS total FROM data"
    )

    assert result.iloc[0]["total"] == 600


def test_group_by(engine):
    result = engine.query(
        """
        SELECT region, SUM(revenue) AS total
        FROM data
        GROUP BY region
        ORDER BY region
        """
    )

    assert result["region"].tolist() == ["East", "West"]
    assert result["total"].tolist() == [400, 200]


def test_dataset_replacement(engine):
    engine.load_dataframe(
        pd.DataFrame({"value": [10, 20]})
    )

    result = engine.query(
        "SELECT SUM(value) AS total FROM data"
    )

    assert result.iloc[0]["total"] == 30