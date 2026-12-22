import pytest

from sql_guard import SQLValidationError, validate_sql


@pytest.mark.parametrize(
    "query",
    [
        "SELECT * FROM data",
        "SELECT SUM(revenue) FROM data",
        """
        SELECT region, SUM(revenue) AS total
        FROM data
        GROUP BY region
        ORDER BY total DESC
        """,
    ],
)
def test_valid_queries(query):
    result = validate_sql(query)

    assert "SELECT" in result
    assert "LIMIT 1000" in result


@pytest.mark.parametrize(
    "query",
    [
        "",
        "DROP TABLE data",
        "DELETE FROM data",
        "UPDATE data SET revenue = 0",
        "INSERT INTO data VALUES (1)",
        "SELECT * FROM data; SELECT * FROM data",
        "SELECT * FROM unknown_table",
        "SELECT 1",
    ],
)
def test_blocked_queries(query):
    with pytest.raises(SQLValidationError):
        validate_sql(query)


def test_enforce_maximum_limit():
    result = validate_sql(
        "SELECT * FROM data LIMIT 5000",
        max_rows=100,
    )

    assert "LIMIT 100" in result


def test_preserve_smaller_limit():
    result = validate_sql(
        "SELECT * FROM data LIMIT 5",
        max_rows=100,
    )

    assert "LIMIT 5" in result