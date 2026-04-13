import argparse
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from src.config import LOG_DIR, OUTPUT_DIR, SCREENSHOT_DIR
from src.reporter import write_json


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _cleanup_by_run_id(run_id: str, dry_run: bool) -> dict[str, int]:
    stats = {"logs_removed": 0, "processed_removed": 0, "daily_removed": 0, "queue_removed": 0, "screenshots_removed": 0}

    tx_log_path = LOG_DIR / "transaction_log.csv"
    tx_rows = _read_csv(tx_log_path)
    if tx_rows:
        keep = [row for row in tx_rows if row.get("run_id") != run_id]
        stats["logs_removed"] = len(tx_rows) - len(keep)
        if not dry_run and tx_rows:
            _write_csv(tx_log_path, keep, list(tx_rows[0].keys()))

    processed_path = OUTPUT_DIR / "processed_invoices.csv"
    processed_rows = _read_csv(processed_path)
    if processed_rows:
        keep = [row for row in processed_rows if row.get("run_id") != run_id]
        stats["processed_removed"] = len(processed_rows) - len(keep)
        if not dry_run:
            _write_csv(processed_path, keep, list(processed_rows[0].keys()))

    daily_path = OUTPUT_DIR / "daily_batch_summary.csv"
    daily_rows = _read_csv(daily_path)
    if daily_rows:
        keep = [row for row in daily_rows if row.get("run_id") != run_id]
        stats["daily_removed"] = len(daily_rows) - len(keep)
        if not dry_run:
            _write_csv(daily_path, keep, list(daily_rows[0].keys()))

    queue_path = OUTPUT_DIR / "exception_queue.json"
    queue_payload = _read_json(queue_path)
    queue_items = queue_payload.get("items", [])
    screenshots_to_remove = [item.get("screenshot_path", "") for item in queue_items if item.get("run_id") == run_id]
    keep_items = [item for item in queue_items if item.get("run_id") != run_id]
    stats["queue_removed"] = len(queue_items) - len(keep_items)
    if not dry_run and queue_payload:
        queue_payload["items"] = keep_items
        write_json(queue_path, queue_payload)

    for shot in screenshots_to_remove:
        shot_path = Path(shot)
        if shot and shot_path.exists():
            stats["screenshots_removed"] += 1
            if not dry_run:
                shot_path.unlink()

    return stats


def _cleanup_by_age(days: int, dry_run: bool) -> dict[str, int]:
    threshold = datetime.now(timezone.utc) - timedelta(days=days)
    removed = {"files_removed": 0}
    targets = [SCREENSHOT_DIR, OUTPUT_DIR / "benchmark"]

    for folder in targets:
        if not folder.exists():
            continue
        for path in folder.glob("**/*"):
            if not path.is_file():
                continue
            modified = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
            if modified < threshold:
                removed["files_removed"] += 1
                if not dry_run:
                    path.unlink()
    return removed


def main() -> None:
    parser = argparse.ArgumentParser(description="Cleanup generated automation artifacts.")
    parser.add_argument("--run-id", default="", help="Remove artifacts associated with run_id.")
    parser.add_argument("--older-than-days", type=int, default=0, help="Remove aged artifacts older than N days.")
    parser.add_argument("--dry-run", action="store_true", help="Preview cleanup actions without deleting files.")
    args = parser.parse_args()

    if not args.run_id and args.older_than_days <= 0:
        raise ValueError("Provide --run-id and/or --older-than-days to perform cleanup")

    summary: dict[str, Any] = {"dry_run": args.dry_run, "run_id": args.run_id, "older_than_days": args.older_than_days}
    if args.run_id:
        summary["run_cleanup"] = _cleanup_by_run_id(args.run_id, args.dry_run)
    if args.older_than_days > 0:
        summary["age_cleanup"] = _cleanup_by_age(args.older_than_days, args.dry_run)

    write_json(OUTPUT_DIR / "cleanup_report.json", summary)
    print(f"Cleanup complete. DryRun={args.dry_run} Summary={summary}")


if __name__ == "__main__":
    main()
