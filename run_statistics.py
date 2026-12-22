import argparse
import json
from pathlib import Path

from data_sources import load_tabular_data
from statistical_analysis import generate_statistical_report


def main():
    parser = argparse.ArgumentParser(
        description="Automated Statistical Analysis"
    )

    parser.add_argument("dataset")

    parser.add_argument(
        "--output",
        default="reports/statistical_report.json",
    )

    args = parser.parse_args()

    df = load_tabular_data(args.dataset)

    report = generate_statistical_report(df)

    output_path = Path(args.output)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(
            report,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nSTATISTICAL ANALYSIS")
    print(f"Dataset rows: {report['total_rows']}")
    print(f"Numeric columns: {report['numeric_columns']}")

    print("\nSTRONG CORRELATIONS")

    for pair in report["strong_correlations"]:
        print(
            f"{pair['column_1']} vs "
            f"{pair['column_2']}: "
            f"{pair['correlation']}"
        )

    print("\nANOMALY DETECTION")

    for column, result in report["anomalies"].items():
        print(
            f"{column}: "
            f"{result['outlier_count']} outliers "
            f"({result['outlier_percentage']}%)"
        )

    print(f"\nReport saved to: {output_path}")


if __name__ == "__main__":
    main()