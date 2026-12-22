import argparse
import json

from analyst_v2 import AnalystV2
from gemini_provider import GeminiSQLProvider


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

        proposed_sql = analyst.plan(args.question)

        print("\nPROPOSED SQL")
        print(proposed_sql)

        approval = input(
            "\nExecute this query? [y/N]: "
        ).strip().lower()

        if approval != "y":
            print("Query cancelled.")
            return

        result = analyst.execute(proposed_sql)

        print("\nVERIFIED ANALYSIS")
        print(json.dumps(result, indent=2, default=str))

    finally:
        analyst.close()


if __name__ == "__main__":
    main()