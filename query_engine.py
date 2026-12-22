import duckdb
import pandas as pd

from sql_guard import validate_sql


class QueryEngine:
    """In-memory DuckDB analytics engine."""

    def __init__(self):
        self.connection = duckdb.connect(
            database=":memory:",
            config={"enable_external_access": False},
        )

    def load_dataframe(self, df: pd.DataFrame) -> None:
        """Load a DataFrame into the analytics database."""

        self.connection.register("incoming_data", df)

        try:
            self.connection.execute(
                """
                CREATE OR REPLACE TABLE data AS
                SELECT * FROM incoming_data
                """
            )
        finally:
            self.connection.unregister("incoming_data")

    def query(self, sql: str) -> pd.DataFrame:
        """Execute trusted internal SQL."""

        return self.connection.execute(sql).fetchdf()

    def query_read_only(
        self,
        sql: str,
        max_rows: int = 1000,
    ) -> pd.DataFrame:
        """Execute a validated analytical query."""

        validated_sql = validate_sql(
            sql,
            max_rows=max_rows,
        )

        return self.query(validated_sql)

    def close(self) -> None:
        self.connection.close()