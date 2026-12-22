import argparse
import json

from analyst_graph import plan_with_graph
from analyst_v2 import AnalystV2
from gemini_provider import (
    GeminiProviderError,
    GeminiSQLProvider,
)


def main():
    parser = argparse.ArgumentParser(
        description="AI Data Analyst Agent V2"
    )

    parser.add_argument("dataset")
    parser.add_argument("question")

    args = parser.parse_args()

    provider = GeminiSQLProvider()

    analyst = AnalystV2(
        sql_generator=provider.generate_sql
    )

    try:
        profile = analyst.load_dataset(args.dataset)

        print("\nDATASET PROFILE")
        print(json.dumps(profile, indent=2, default=str))

        planning_result = plan_with_graph(
            analyst,
            args.question,
            max_attempts=3,
        )

        print("\nQUERY PLANNING")
        print(f"Attempts: {planning_result['attempts']}")
        print(f"Status: {planning_result['status']}")

        if planning_result["status"] != "approved_for_review":
            print(
                "Query rejected:",
                planning_result.get("error", ""),
            )
            return 1

        proposed_sql = planning_result["validated_sql"]

        print("\nPROPOSED SQL")
        print(proposed_sql)

        approval = input(
            "\nExecute this query? [y/N]: "
        ).strip().lower()

        if approval != "y":
            print("Query cancelled.")
            return 0

        result = analyst.execute(proposed_sql)

        print("\nVERIFIED ANALYSIS")
        print(json.dumps(result, indent=2, default=str))

        return 0

    finally:
        analyst.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())

    except GeminiProviderError as error:
        print(f"\nAI SERVICE ERROR: {error}")
        raise SystemExit(1) from None