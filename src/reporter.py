import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_processed_csv(path: Path, processed_rows: List[Dict[str, str]]) -> None:
    fieldnames = [
        "run_id",
        "correlation_id",
        "invoice_id",
        "vendor_id",
        "po_number",
        "subtotal",
        "tax_amount",
        "total_amount",
        "status",
        "processed_at",
    ]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(processed_rows)


def write_input_rejects_csv(path: Path, rows: List[Dict[str, str]]) -> None:
    fieldnames = ["row_number", "invoice_id", "reason_code", "raw_payload"]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, payload: Dict) -> None:
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)


def write_transaction_log_csv(path: Path, rows: List[Dict[str, str]]) -> None:
    fieldnames = [
        "run_id",
        "correlation_id",
        "timestamp",
        "process_name",
        "process_version",
        "invoice_id",
        "attempt",
        "status",
        "exception_type",
        "error_code",
        "message",
        "screenshot_path",
        "duration_ms",
    ]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def append_daily_batch_summary(path: Path, row: Dict[str, str]) -> None:
    fieldnames = [
        "run_date",
        "run_timestamp",
        "run_id",
        "environment",
        "process_name",
        "process_version",
        "source_records",
        "total_records",
        "input_rejects",
        "successful",
        "exceptions",
        "success_rate_pct",
        "exception_rate_pct",
        "input_reject_rate_pct",
        "sla_breach_count",
        "sla_breach",
    ]
    write_header = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


def write_run_report(path: Path, summary: Dict, exception_breakdown: Dict[str, int], kpis: Dict) -> None:
    lines = [
        "# Run Report",
        "",
        f"- Run timestamp (UTC): `{summary['run_timestamp']}`",
        f"- Run ID: `{summary['run_id']}`",
        f"- Process: `{summary['process_name']}`",
        f"- Version: `{summary['process_version']}`",
        f"- Environment: `{summary['environment']}`",
        f"- Robot: `{summary['robot_name']}@{summary['machine_name']}`",
        f"- Total records: `{summary['total_records']}`",
        f"- Source records: `{summary['source_records']}`",
        f"- Input rejects: `{summary['input_rejects']}`",
        f"- Successful: `{summary['successful']}`",
        f"- Exceptions: `{summary['exceptions']}`",
        "",
        "## KPI",
        f"- Success rate: `{kpis['success_rate_pct']}%`",
        f"- Exception rate: `{kpis['exception_rate_pct']}%`",
        f"- Input reject rate: `{kpis['input_reject_rate_pct']}%`",
        f"- Business exceptions: `{kpis['business_exception_count']}`",
        f"- System exceptions: `{kpis['system_exception_count']}`",
        f"- Transactions retried: `{kpis['retried_transactions']}`",
        f"- Max retry reached: `{kpis['max_retry_reached_count']}`",
        f"- Average attempts per transaction: `{kpis['avg_attempts_per_transaction']}`",
        f"- Average processing time per transaction: `{kpis['avg_processing_ms']} ms`",
        f"- SLA breach count: `{kpis['sla_breach_count']}`",
        f"- SLA breach: `{kpis['sla_breach']}`",
        "",
        "## Exception Breakdown",
    ]
    if not exception_breakdown:
        lines.append("- None")
    else:
        for code, count in sorted(exception_breakdown.items()):
            lines.append(f"- `{code}`: {count}")
    lines.append("")
    lines.append("## Operational Notes")
    lines.append("- Transaction logs are persisted in CSV format for audit and triage.")
    lines.append("- Queue payload is generated for business exceptions and exhausted retries.")
    lines.append("- Failure screenshot artifacts are generated for exception attempts.")
    if kpis.get("sla_breaches"):
        lines.append("- SLA breaches detected:")
        for breach in kpis["sla_breaches"]:
            lines.append(f"  - {breach}")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
