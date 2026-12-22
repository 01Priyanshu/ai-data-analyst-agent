import pytest

from sql_guard import SQLValidationError, validate_sql


@pytest.mark.parametrize(
    "query",
    [
        "SELECT * FROM read_csv_auto('example.csv')",
        "SELECT * FROM read_parquet('example.parquet')",
        "SELECT * FROM read_json_auto('example.json')",
        "SELECT * FROM information_schema.tables",
        "SELECT * FROM sqlite_master",
        "ATTACH 'example.db' AS external_db",
        "COPY data TO 'example.csv'",
        "INSTALL httpfs",
        "LOAD httpfs",
        "PRAGMA database_list",
        "SELECT * FROM data; DROP TABLE data",
        "SELECT * FROM data UNION ALL SELECT * FROM data",
        "SELECT * FROM data AS a CROSS JOIN data AS b",
        ("SELECT * FROM data WHERE Revenue > "
        "(SELECT AVG(Revenue) FROM data)"),
    ],
)
def test_disallowed_sql_operations(query):
    with pytest.raises(SQLValidationError):
        validate_sql(query)


@pytest.mark.parametrize(
    "query",
    [
        "SELECT COUNT(*) FROM data",
        "SELECT SUM(Revenue) FROM data",
        ("SELECT Region, SUM(Revenue) FROM data "
        "GROUP BY Region"),
        "SELECT * FROM data WHERE Region = 'North'",
    ],
)
def test_legitimate_analytical_queries(query):
    validated = validate_sql(query)

    assert validated
    assert "SELECT" in validated.upper()


def test_excessive_result_limit():
    validated = validate_sql(
        "SELECT * FROM data LIMIT 1000000",
        max_rows=100,
    )

    assert "LIMIT 100" in validated.upper()