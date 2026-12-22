import json

from query_engine import QueryEngine
from sql_guard import validate_sql


def build_query_evidence(
    engine: QueryEngine,
    sql: str,
    max_rows: int = 100,
) -> dict:
    """Build evidence using actual database results."""

    validated_sql = validate_sql(
        sql,
        max_rows=max_rows,
    )

    result = engine.query_read_only(
        validated_sql,
        max_rows=max_rows,
    )

    records = json.loads(
        result.to_json(
            orient="records",
            date_format="iso",
        )
    )

    return {
        "sql_query": validated_sql,
        "rows_returned": len(result),
        "columns": result.columns.tolist(),
        "data": records,
        "source": "DuckDB query execution",
        "row_limit": max_rows,
    }