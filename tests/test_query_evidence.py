import pandas as pd
import pytest

from query_engine import QueryEngine
from query_evidence import build_query_evidence
from sql_guard import SQLValidationError


@pytest.fixture
def engine():
    instance = QueryEngine()

    instance.load_dataframe(
        pd.DataFrame(
            {
                "region": ["East", "West", "East"],
                "revenue": [100, 200, 300],
            }
        )
    )

    yield instance

    instance.close()


def test_verified_numerical_evidence(engine):
    evidence = build_query_evidence(
        engine,
        "SELECT SUM(revenue) AS total FROM data",
    )

    assert evidence["data"][0]["total"] == 600
    assert evidence["rows_returned"] == 1
    assert evidence["source"] == "DuckDB query execution"


def test_reject_invalid_evidence_query(engine):
    with pytest.raises(SQLValidationError):
        build_query_evidence(
            engine,
            "DELETE FROM data",
        )