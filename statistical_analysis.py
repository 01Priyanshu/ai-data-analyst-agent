import math

import pandas as pd


def finite_number(value):
    """Convert a numeric value into a JSON-compatible number."""

    if pd.isna(value):
        return None

    number = float(value)

    return number if math.isfinite(number) else None


def generate_statistical_report(df: pd.DataFrame) -> dict:
    """Generate descriptive statistics and anomaly reports."""

    numeric = df.select_dtypes(include="number").replace(
        [float("inf"), float("-inf")],
        float("nan"),
    )

    statistics = {}
    anomalies = {}

    for column in numeric.columns:
        series = numeric[column]
        valid = series.dropna()

        statistics[str(column)] = {
            "count": int(valid.count()),
            "missing_or_nonfinite": int(series.isna().sum()),
            "mean": finite_number(valid.mean()),
            "median": finite_number(valid.median()),
            "std": finite_number(valid.std()),
            "min": finite_number(valid.min()),
            "max": finite_number(valid.max()),
            "q1": finite_number(valid.quantile(0.25)),
            "q3": finite_number(valid.quantile(0.75)),
        }

        if len(valid) < 4:
            continue

        q1 = valid.quantile(0.25)
        q3 = valid.quantile(0.75)

        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        mask = (
            series.lt(lower_bound)
            | series.gt(upper_bound)
        ).fillna(False)

        positions = mask.to_numpy().nonzero()[0].tolist()

        anomalies[str(column)] = {
            "method": "IQR",
            "lower_bound": finite_number(lower_bound),
            "upper_bound": finite_number(upper_bound),
            "outlier_count": len(positions),
            "outlier_percentage": round(
                len(positions) / len(valid) * 100,
                2,
            ),
            "row_positions": positions[:20],
            "preview_truncated": len(positions) > 20,
        }

    correlation = numeric.corr(
        method="pearson",
        min_periods=3,
    )

    correlation_matrix = {
        str(column): {
            str(other): finite_number(
                correlation.loc[column, other]
            )
            for other in correlation.columns
        }
        for column in correlation.columns
    }

    strong_correlations = []

    columns = list(correlation.columns)

    for index, first in enumerate(columns):
        for second in columns[index + 1:]:
            value = finite_number(
                correlation.loc[first, second]
            )

            if value is not None and abs(value) >= 0.8:
                strong_correlations.append(
                    {
                        "column_1": str(first),
                        "column_2": str(second),
                        "correlation": round(value, 4),
                        "direction": (
                            "positive" if value > 0
                            else "negative"
                        ),
                    }
                )

    strong_correlations.sort(
        key=lambda pair: abs(pair["correlation"]),
        reverse=True,
    )

    return {
        "total_rows": len(df),
        "numeric_columns": len(numeric.columns),
        "descriptive_statistics": statistics,
        "correlation_matrix": correlation_matrix,
        "strong_correlations": strong_correlations,
        "anomalies": anomalies,
    }