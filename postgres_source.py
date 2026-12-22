import os

import pandas as pd
import psycopg
from psycopg import sql


class PostgresSource:
    """Read-only PostgreSQL data source."""

    def __init__(self):
        self.host = os.getenv(
            "ANALYST_PG_HOST",
            "127.0.0.1",
        )

        self.port = int(
            os.getenv("ANALYST_PG_PORT", "5433")
        )

        self.database = os.getenv(
            "ANALYST_PG_DATABASE",
            "analyst_demo",
        )

        self.username = os.getenv(
            "ANALYST_PG_USER",
            "analyst_reader",
        )

        self.password = os.getenv(
            "ANALYST_POSTGRES_PASSWORD"
        )

        if not self.password:
            raise ValueError(
                "ANALYST_POSTGRES_PASSWORD is not configured."
            )

    def load_table(
        self,
        schema: str,
        table: str,
        max_rows: int = 50_000,
    ) -> pd.DataFrame:
        """Load a bounded table snapshot into a DataFrame."""

        if max_rows < 1:
            raise ValueError(
                "max_rows must be positive."
            )

        with psycopg.connect(
            host=self.host,
            port=self.port,
            dbname=self.database,
            user=self.username,
            password=self.password,
            connect_timeout=5,
            options=(
                "-c statement_timeout=5000 "
                "-c lock_timeout=2000"
            ),
        ) as connection:

            connection.read_only = True

            with connection.cursor() as cursor:
                query = sql.SQL(
                    "SELECT * FROM {} LIMIT %s"
                ).format(
                    sql.Identifier(schema, table)
                )

                cursor.execute(
                    query,
                    (max_rows + 1,),
                )

                records = cursor.fetchall()

                columns = [
                    column.name
                    for column in cursor.description
                ]

        if len(records) > max_rows:
            raise ValueError(
                f"Table exceeds the {max_rows} row limit."
            )

        return pd.DataFrame.from_records(
            records,
            columns=columns,
        )