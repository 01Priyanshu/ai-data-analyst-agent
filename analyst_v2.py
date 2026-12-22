from collections.abc import Callable
from pathlib import Path

import pandas as pd

from data_quality import generate_quality_report
from data_sources import load_tabular_data
from query_engine import QueryEngine
from query_evidence import build_query_evidence
from sql_guard import validate_sql


class AnalystV2:
    """Evidence-grounded analytical workflow."""

    def __init__(
        self,
        sql_generator: Callable[[str, dict], str],
    ):
        self.sql_generator = sql_generator
        self.engine = QueryEngine()
        self.schema = {}
        self.profile = None

    def load_dataset(self, file_path: str | Path) -> dict:
        """Load a dataset from a supported file."""

        df = load_tabular_data(file_path)

        return self.load_dataframe(df)

    def load_dataframe(self, df: pd.DataFrame) -> dict:
        """Load an existing DataFrame into the analytics engine."""

        profile = generate_quality_report(df)

        self.engine.load_dataframe(df)

        self.schema = {
            str(column): str(dtype)
            for column, dtype in df.dtypes.items()
        }

        self.profile = profile

        return self.profile

    def plan(self, question: str) -> str:
        """Generate and validate a proposed SQL query."""

        if self.profile is None:
            raise ValueError("Load a dataset first.")

        if not question.strip():
            raise ValueError("Question cannot be empty.")

        generated_sql = self.sql_generator(
            question,
            self.schema,
        )

        return validate_sql(
            generated_sql,
            max_rows=100,
        )

    def execute(self, sql: str) -> dict:
        """Execute an approved query and return evidence."""

        if self.profile is None:
            raise ValueError("Load a dataset first.")

        evidence = build_query_evidence(
            self.engine,
            sql,
            max_rows=100,
        )

        evidence["answer"] = self.summarize(evidence)

        return evidence

    @staticmethod
    def summarize(evidence: dict) -> str:
        """Generate a deterministic summary from query results."""

        records = evidence["data"]

        if not records:
            return "The query returned no matching records."

        if len(records) == 1:
            values = []

            for column, value in records[0].items():
                if value is None:
                    value = "unavailable"

                values.append(f"{column}: {value}")

            return " | ".join(values)

        return (
            f"The query returned {len(records)} rows. "
            "See the result data for the calculated values."
        )

    def close(self) -> None:
        """Close the analytics database connection."""

        self.engine.close()