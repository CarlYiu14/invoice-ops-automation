import argparse
import csv
import json
from pathlib import Path
from typing import Dict, List
from uuid import uuid4

from src.config import INVOICE_FILE, OUTPUT_DIR, PO_FILE, VENDOR_FILE
from src.models import InvoiceRecord
from src.reporter import utc_now, write_json
from src.rules import run_all_rules


def _read_vendor_master(path: Path) -> set[str]:
    with path.open("r", encoding="utf-8-sig") as file:
        return {row["vendor_id"].strip() for row in csv.DictReader(file)}


def _read_po_master(path: Path) -> dict[str, float]:
    with path.open("r", encoding="utf-8-sig") as file:
        return {row["po_number"].strip(): float(row["expected_subtotal"]) for row in csv.DictReader(file)}


def _read_invoice_map(path: Path) -> Dict[str, Dict[str, str]]:
    with path.open("r", encoding="utf-8-sig") as file:
        return {row["invoice_id"].strip(): row for row in csv.DictReader(file)}


def _row_to_invoice(row: Dict[str, str]) -> InvoiceRecord:
    return InvoiceRecord(
        invoice_id=row["invoice_id"].strip(),
        vendor_id=row["vendor_id"].strip(),
        po_number=row["po_number"].strip(),
        province=row["province"].strip(),
        subtotal=float(row["subtotal"]),
        tax_amount=float(row["tax_amount"]),
        total_amount=float(row["total_amount"]),
        currency=row["currency"].strip(),
        invoice_date=row["invoice_date"].strip(),
    )


def _parse_csv_filter(raw: str) -> set[str]:
    if not raw.strip():
        return set()
    return {item.strip() for item in raw.split(",") if item.strip()}


def _filter_queue_items(
    queue_items: List[Dict],
    error_codes: set[str],
    batch_dates: set[str],
    invoice_ids: set[str],
) -> List[Dict]:
    filtered: List[Dict] = []
    for item in queue_items:
        if error_codes and item.get("error_code", "") not in error_codes:
            continue

        queued_at = item.get("queued_at", "")
        run_date = queued_at[:10] if len(queued_at) >= 10 else ""
        if batch_dates and run_date not in batch_dates:
            continue

        invoice_id = item.get("invoice_id", "")
        if invoice_ids and invoice_id not in invoice_ids:
            continue
        filtered.append(item)
    return filtered


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay queued exceptions after source correction.")
    parser.add_argument(
        "--queue-file",
        default=str(OUTPUT_DIR / "exception_queue.json"),
        help="Queue payload path to replay.",
    )
    parser.add_argument(
        "--corrected-input",
        default="",
        help="Optional corrected invoice CSV to use during replay.",
    )
    parser.add_argument(
        "--error-code",
        default="",
        help="Replay only items matching one or more error codes (comma-separated).",
    )
    parser.add_argument(
        "--batch-date",
        default="",
        help="Replay only items matching one or more batch dates (YYYY-MM-DD, comma-separated).",
    )
    parser.add_argument(
        "--invoice-id",
        default="",
        help="Replay only items matching one or more invoice IDs (comma-separated).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Evaluate replay outcome without applying replay actions.",
    )
    args = parser.parse_args()
    replay_run_id = f"replay-{uuid4().hex[:12]}"

    queue_file = Path(args.queue_file)
    if not queue_file.exists():
        raise FileNotFoundError(f"Queue file not found: {queue_file}")

    with queue_file.open("r", encoding="utf-8") as file:
        queue_payload = json.load(file)
    queue_items = queue_payload.get("items", [])

    error_codes = _parse_csv_filter(args.error_code)
    batch_dates = _parse_csv_filter(args.batch_date)
    invoice_ids = _parse_csv_filter(args.invoice_id)
    selected_queue_items = _filter_queue_items(queue_items, error_codes, batch_dates, invoice_ids)

    vendor_master = _read_vendor_master(VENDOR_FILE)
    po_master = _read_po_master(PO_FILE)
    base_invoice_map = _read_invoice_map(INVOICE_FILE)
    corrected_map = _read_invoice_map(Path(args.corrected_input)) if args.corrected_input else {}

    replay_success = []
    replay_failed = []
    replay_seen_ids: set[str] = set()

    for item in selected_queue_items:
        invoice_id = item["invoice_id"]
        correlation_id = item.get("correlation_id", f"{replay_run_id}:{invoice_id}")
        row = corrected_map.get(invoice_id, base_invoice_map.get(invoice_id))
        if not row:
            replay_failed.append(
                {
                    "replay_run_id": replay_run_id,
                    "correlation_id": correlation_id,
                    "invoice_id": invoice_id,
                    "status": "FAILED",
                    "reason": "SOURCE_NOT_FOUND",
                    "replayed_at": utc_now(),
                }
            )
            continue

        invoice = _row_to_invoice(row)
        result = run_all_rules(invoice, vendor_master, po_master, replay_seen_ids)
        if args.dry_run:
            if result.is_valid:
                replay_success.append(
                    {
                        "replay_run_id": replay_run_id,
                        "correlation_id": correlation_id,
                        "invoice_id": invoice.invoice_id,
                        "status": "DRY_RUN_SUCCESS",
                        "replayed_at": utc_now(),
                    }
                )
            else:
                replay_failed.append(
                    {
                        "replay_run_id": replay_run_id,
                        "correlation_id": correlation_id,
                        "invoice_id": invoice.invoice_id,
                        "status": "DRY_RUN_FAILED",
                        "reason": result.code,
                        "message": result.message,
                        "replayed_at": utc_now(),
                    }
                )
            continue

        if result.is_valid:
            replay_seen_ids.add(invoice.invoice_id)
            replay_success.append(
                {
                    "replay_run_id": replay_run_id,
                    "correlation_id": correlation_id,
                    "invoice_id": invoice.invoice_id,
                    "status": "SUCCESS",
                    "replayed_at": utc_now(),
                }
            )
        else:
            replay_failed.append(
                {
                    "replay_run_id": replay_run_id,
                    "correlation_id": correlation_id,
                    "invoice_id": invoice.invoice_id,
                    "status": "FAILED",
                    "reason": result.code,
                    "message": result.message,
                    "replayed_at": utc_now(),
                }
            )

    replay_report = {
        "replay_run_id": replay_run_id,
        "replay_timestamp": utc_now(),
        "dry_run": args.dry_run,
        "source_queue": str(queue_file),
        "source_items": len(queue_items),
        "selected_items": len(selected_queue_items),
        "applied_filters": {
            "error_codes": sorted(error_codes),
            "batch_dates": sorted(batch_dates),
            "invoice_ids": sorted(invoice_ids),
        },
        "replay_success_count": len(replay_success),
        "replay_failed_count": len(replay_failed),
        "replay_success": replay_success,
        "replay_failed": replay_failed,
    }
    write_json(OUTPUT_DIR / "queue_replay_report.json", replay_report)
    print(
        "Queue replay complete. "
        f"DryRun={replay_report['dry_run']} "
        f"Selected={replay_report['selected_items']} "
        f"Success={replay_report['replay_success_count']} "
        f"Failed={replay_report['replay_failed_count']}"
    )


if __name__ == "__main__":
    main()
