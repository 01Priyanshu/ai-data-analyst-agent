import duckdb
import pandas as pd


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
        """Execute trusted analytical SQL."""

        return self.connection.execute(sql).fetchdf()

    def close(self) -> None:
        self.connection.close()
        