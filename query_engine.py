import math
from threading import RLock, Timer

import duckdb
import pandas as pd

from sql_guard import validate_sql


class QueryEngine:
    """Resource-constrained in-memory analytics engine."""

    def __init__(
        self,
        memory_limit: str = "512MB",
        threads: int = 4,
        query_timeout_seconds: float = 10.0,
    ):
        if (
            not isinstance(threads, int)
            or isinstance(threads, bool)
            or threads < 1
        ):
            raise ValueError(
                "Threads must be a positive integer."
            )

        if (
            not isinstance(
                query_timeout_seconds,
                (int, float),
            )
            or isinstance(query_timeout_seconds, bool)
            or not math.isfinite(query_timeout_seconds)
            or query_timeout_seconds <= 0
        ):
            raise ValueError(
                "Query timeout must be positive and finite."
            )

        self.query_timeout_seconds = query_timeout_seconds
        self._lock = RLock()

        self.connection = duckdb.connect(
            database=":memory:",
            config={
                "enable_external_access": False,
                "allow_community_extensions": False,
                "allow_unsigned_extensions": False,
                "autoinstall_known_extensions": False,
                "autoload_known_extensions": False,
                "allow_persistent_secrets": False,
                "memory_limit": memory_limit,
                "threads": threads,
            },
        )

        try:
            self.connection.execute(
                "SET lock_configuration = true"
            )

        except duckdb.Error:
            self.connection.close()
            raise

    def load_dataframe(
        self,
        df: pd.DataFrame,
    ) -> None:
        """Load a DataFrame into the analytics database."""

        with self._lock:
            self.connection.register(
                "incoming_data",
                df,
            )

            try:
                self.connection.execute(
                    """
                    CREATE OR REPLACE TABLE data AS
                    SELECT * FROM incoming_data
                    """
                )

            finally:
                self.connection.unregister(
                    "incoming_data"
                )

    def query(self, sql: str) -> pd.DataFrame:
        """Execute trusted internal SQL."""

        with self._lock:
            return self.connection.execute(
                sql
            ).fetchdf()

    def query_read_only(
        self,
        sql: str,
        max_rows: int = 1000,
    ) -> pd.DataFrame:
        """Execute validated SQL with an interruption timer."""

        validated_sql = validate_sql(
            sql,
            max_rows=max_rows,
        )

        with self._lock:
            timer = Timer(
                self.query_timeout_seconds,
                self.connection.interrupt,
            )

            timer.daemon = True
            timer.start()

            try:
                return self.connection.execute(
                    validated_sql
                ).fetchdf()

            finally:
                timer.cancel()
                timer.join()

    def close(self) -> None:
        """Release database resources."""

        with self._lock:
            self.connection.close()