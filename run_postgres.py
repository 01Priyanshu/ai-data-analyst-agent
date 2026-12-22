import json

from analyst_v2 import AnalystV2
from postgres_source import PostgresSource
from statistical_analysis import generate_statistical_report


def main():
    source = PostgresSource()

    df = source.load_table(
        schema="public",
        table="sales",
    )

    print("\nPOSTGRESQL CONNECTION SUCCESSFUL")
    print(f"Records loaded: {len(df)}")
    print(f"Columns loaded: {len(df.columns)}")

    analyst = AnalystV2(
        sql_generator=lambda question, schema: ""
    )

    try:
        profile = analyst.load_dataframe(df)

        print("\nDATA QUALITY")
        print(
            "Completeness:",
            profile["completeness_percentage"],
        )
        print(
            "Duplicate rows:",
            profile["duplicate_rows"],
        )

        result = analyst.execute(
            """
            SELECT Region,
                   SUM(Revenue) AS total_revenue
            FROM data
            GROUP BY Region
            ORDER BY total_revenue DESC
            """
        )

        print("\nREGIONAL REVENUE ANALYSIS")
        print(json.dumps(result, indent=2))

        statistics = generate_statistical_report(df)

        print("\nSTRONG CORRELATIONS")
        print(
            json.dumps(
                statistics["strong_correlations"],
                indent=2,
            )
        )

    finally:
        analyst.close()


if __name__ == "__main__":
    main()