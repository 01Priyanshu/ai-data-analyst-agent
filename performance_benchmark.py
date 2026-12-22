import argparse
import gc
import json
import os
import platform
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from time import perf_counter

import duckdb
import pandas as pd
import psutil

from analyst_v2 import AnalystV2
from synthetic_data import generate_sales_data

WORKLOAD = {
    "row_count": (
        "SELECT COUNT(*) AS total_rows FROM data"
    ),
    "total_revenue": (
        "SELECT SUM(Revenue) AS total_revenue FROM data"
    ),
    "regional_revenue": """
        SELECT Region, SUM(Revenue) AS total_revenue
        FROM data
        GROUP BY Region
        ORDER BY total_revenue DESC
    """,
    "filtered_aggregation": """
        SELECT SUM(Profit) AS total_profit
        FROM data
        WHERE Region = 'North'
    """,
    "top_products": """
        SELECT Product, SUM(Profit) AS total_profit
        FROM data
        GROUP BY Product
        ORDER BY total_profit DESC
        LIMIT 3
    """,
}


def memory_usage_mb():
    """Return current process resident memory in MiB."""

    process = psutil.Process(os.getpid())

    return round(
        process.memory_info().rss / (1024 ** 2),
        2,
    )


def benchmark_dataset(
    row_count: int,
    repeats: int = 5,
    seed: int = 42,
):
    """Benchmark ingestion and analytical query execution."""

    if repeats < 1:
        raise ValueError("Repeats must be greater than zero.")

    gc.collect()

    memory_before = memory_usage_mb()

    started = perf_counter()

    df = generate_sales_data(
        row_count,
        seed=seed,
    )

    generation_seconds = (
        perf_counter() - started
    )

    dataframe_memory = (
        df.memory_usage(deep=True).sum()
        / (1024 ** 2)
    )

    analyst = AnalystV2(
        sql_generator=lambda question, schema: (
            "SELECT COUNT(*) FROM data"
        )
    )

    try:
        started = perf_counter()

        analyst.load_dataframe(df)

        ingestion_seconds = (
            perf_counter() - started
        )

        memory_after = memory_usage_mb()

        count_result = analyst.execute(
            WORKLOAD["row_count"]
        )

        loaded_rows = count_result["data"][0][
            "total_rows"
        ]

        if loaded_rows != row_count:
            raise ValueError(
                "Dataset row-count validation failed."
            )

        query_metrics = {}

        for name, sql in WORKLOAD.items():
            # Warm-up execution excluded from timing.
            analyst.execute(sql)

            timings = []
            returned_rows = 0

            for _ in range(repeats):
                started = perf_counter()

                result = analyst.execute(sql)

                elapsed = (
                    perf_counter() - started
                ) * 1000

                if "error" in result:
                    raise ValueError(result["error"])

                timings.append(elapsed)

                returned_rows = result[
                    "rows_returned"
                ]

            query_metrics[name] = {
                "median_ms": round(
                    median(timings),
                    3,
                ),
                "minimum_ms": round(
                    min(timings),
                    3,
                ),
                "maximum_ms": round(
                    max(timings),
                    3,
                ),
                "repeats": repeats,
                "returned_rows": returned_rows,
            }

        return {
            "rows": row_count,
            "columns": len(df.columns),
            "generation_seconds": round(
                generation_seconds,
                4,
            ),
            "ingestion_seconds": round(
                ingestion_seconds,
                4,
            ),
            "ingestion_rows_per_second": round(
                row_count / ingestion_seconds,
                2,
            ),
            "dataframe_memory_mib": round(
                float(dataframe_memory),
                2,
            ),
            "process_rss_before_mib": memory_before,
            "process_rss_after_ingestion_mib": (
                memory_after
            ),
            "queries": query_metrics,
        }

    finally:
        analyst.close()


def main():
    parser = argparse.ArgumentParser(
        description="Large-scale analytics benchmark"
    )

    parser.add_argument(
        "--sizes",
        type=int,
        nargs="+",
        default=[
            10000,
            100000,
            500000,
            1000000,
        ],
    )

    parser.add_argument(
        "--repeats",
        type=int,
        default=5,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "reports/scalability_benchmark.json"
        ),
    )

    args = parser.parse_args()

    if any(size < 1 for size in args.sizes):
        parser.error("All dataset sizes must be positive.")

    if args.repeats < 1:
        parser.error("Repeats must be positive.")

    results = []

    print("\nSCALABILITY BENCHMARK")
    print("=" * 55)

    for size in args.sizes:
        print(f"\nBenchmarking {size:,} rows...")

        result = benchmark_dataset(
            size,
            repeats=args.repeats,
            seed=args.seed,
        )

        results.append(result)

        print(
            "Generation: "
            f"{result['generation_seconds']} sec"
        )

        print(
            "Ingestion: "
            f"{result['ingestion_seconds']} sec"
        )

        print(
            "Throughput: "
            f"{result['ingestion_rows_per_second']:,.0f}"
            " rows/sec"
        )

        print(
            "DataFrame memory: "
            f"{result['dataframe_memory_mib']} MiB"
        )

        print(
            "Process RSS after ingestion: "
            f"{result['process_rss_after_ingestion_mib']}"
            " MiB"
        )

        print("\nQUERY PERFORMANCE")

        for name, metrics in (
            result["queries"].items()
        ):
            print(
                f"  {name}: "
                f"{metrics['median_ms']} ms (median)"
            )

        gc.collect()

    report = {
        "metadata": {
            "timestamp_utc": datetime.now(
                UTC
            ).isoformat(),
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "duckdb_version": duckdb.__version__,
            "pandas_version": pd.__version__,
            "cpu_logical_cores": os.cpu_count(),
            "system_memory_gib": round(
                psutil.virtual_memory().total
                / (1024 ** 3),
                2,
            ),
            "seed": args.seed,
            "repeats": args.repeats,
            "dataset_type": "synthetic sales transactions",
        },
        "results": results,
    }

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    args.output.write_text(
        json.dumps(
            report,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\nBENCHMARK COMPLETED")
    print(f"Report saved to: {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())