import argparse
import csv
import json
from pathlib import Path
from typing import Any

from src.config import LOG_DIR, OUTPUT_DIR
from src.reporter import write_json


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _resolve_run_id(args_run_id: str, latest_summary: dict[str, Any]) -> str:
    if args_run_id:
        return args_run_id.strip()
    run_id = str(latest_summary.get("run_id", "")).strip()
    if not run_id:
        raise ValueError("run_id not provided and latest run summary does not contain run_id")
    return run_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Lookup all artifacts for a given run_id.")
    parser.add_argument("--run-id", default="", help="Target run_id to query.")
    parser.add_argument(
        "--output-file",
        default=str(OUTPUT_DIR / "run_lookup_report.json"),
        help="Destination JSON file for lookup report.",
    )
    args = parser.parse_args()

    run_summary = _load_json(OUTPUT_DIR / "run_summary.json")
    run_id = _resolve_run_id(args.run_id, run_summary)

    queue_payload = _load_json(OUTPUT_DIR / "exception_queue.json")
    queue_items = queue_payload.get("items", [])
    queue_matches = [item for item in queue_items if item.get("run_id") == run_id]

    tx_logs = _read_csv(LOG_DIR / "transaction_log.csv")
    tx_matches = [row for row in tx_logs if row.get("run_id") == run_id]

    processed_rows = _read_csv(OUTPUT_DIR / "processed_invoices.csv")
    processed_matches = [row for row in processed_rows if row.get("run_id") == run_id]

    replay_report = _load_json(OUTPUT_DIR / "queue_replay_report.json")
    replay_matches = []
    for key in ("replay_success", "replay_failed"):
        for item in replay_report.get(key, []):
            correlation_id = str(item.get("correlation_id", ""))
            if correlation_id.startswith(f"{run_id}:"):
                replay_matches.append(item)

    lookup_report = {
        "run_id": run_id,
        "latest_run_summary_matches_run_id": run_summary.get("run_id") == run_id,
        "summary": run_summary if run_summary.get("run_id") == run_id else {},
        "queue_matches_count": len(queue_matches),
        "transaction_log_matches_count": len(tx_matches),
        "processed_matches_count": len(processed_matches),
        "replay_matches_count": len(replay_matches),
        "queue_matches": queue_matches,
        "transaction_log_matches": tx_matches,
        "processed_matches": processed_matches,
        "replay_matches": replay_matches,
    }

    output_file = Path(args.output_file)
    write_json(output_file, lookup_report)
    print(
        "Run lookup complete. "
        f"RunId={run_id} "
        f"TxLogs={lookup_report['transaction_log_matches_count']} "
        f"Queue={lookup_report['queue_matches_count']} "
        f"Processed={lookup_report['processed_matches_count']} "
        f"ReplayLinks={lookup_report['replay_matches_count']}"
    )


if __name__ == "__main__":
    main()
