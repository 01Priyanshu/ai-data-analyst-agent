import pandas as pd


def generate_quality_report(df: pd.DataFrame) -> dict:
    """Generate a deterministic dataset quality report."""

    rows, columns = df.shape
    total_cells = rows * columns
    missing_cells = int(df.isna().sum().sum())

    column_reports = []

    for column in df.columns:
        series = df[column]

        column_reports.append(
            {
                "name": str(column),
                "dtype": str(series.dtype),
                "missing_count": int(series.isna().sum()),
                "missing_percentage": round(
                    series.isna().mean() * 100, 2
                ) if rows else 0.0,
                "unique_values": int(series.nunique()),
                "is_constant": bool(
                    series.nunique(dropna=True) <= 1
                ),
            }
        )

    return {
        "rows": rows,
        "columns": columns,
        "missing_values": missing_cells,
        "duplicate_rows": int(df.duplicated().sum()),
        "completeness_percentage": round(
            (1 - missing_cells / total_cells) * 100, 2
        ) if total_cells else 0.0,
        "memory_usage_bytes": int(
            df.memory_usage(deep=True).sum()
        ),
        "column_details": column_reports,
    }