import argparse

from .pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run invoice operations automation pipeline.")
    parser.add_argument(
        "--env",
        choices=["dev", "uat", "prod"],
        default=None,
        help="Execution environment profile.",
    )
    args = parser.parse_args()

    summary = run_pipeline(environment=args.env)
    print("Automation run complete.")
    print(
        f"RunId={summary['run_id']} | "
        f"Process={summary['process_name']} v{summary['process_version']} | "
        f"Env={summary['environment']} | "
        f"Total={summary['total_records']} | "
        f"Success={summary['successful']} | "
        f"Exceptions={summary['exceptions']} | "
        f"SuccessRate={summary['kpis']['success_rate_pct']}%"
    )


if __name__ == "__main__":
    main()
