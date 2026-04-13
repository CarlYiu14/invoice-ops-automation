import csv
import sqlite3
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Set
from uuid import uuid4

from .config import (
    DB_PATH,
    INVOICE_FILE,
    LOG_DIR,
    OUTPUT_DIR,
    PO_FILE,
    SCREENSHOT_DIR,
    VENDOR_FILE,
    load_orchestrator_settings,
)
from .data_contracts import validate_invoice_row
from .models import InvoiceRecord
from .reporter import (
    append_daily_batch_summary,
    utc_now,
    write_input_rejects_csv,
    write_json,
    write_processed_csv,
    write_run_report,
    write_transaction_log_csv,
)
from .rules import run_all_rules


def _read_vendor_master(path: Path) -> Set[str]:
    with path.open("r", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        return {row["vendor_id"].strip() for row in reader if row.get("vendor_id")}


def _read_po_master(path: Path) -> Dict[str, float]:
    with path.open("r", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        return {
            row["po_number"].strip(): float(row["expected_subtotal"])
            for row in reader
            if row.get("po_number") and row.get("expected_subtotal")
        }


def _read_invoices(path: Path) -> tuple[List[InvoiceRecord], List[Dict[str, str]]]:
    invoices: List[InvoiceRecord] = []
    input_rejects: List[Dict[str, str]] = []
    with path.open("r", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for idx, row in enumerate(reader, start=2):
            is_valid, reason = validate_invoice_row(row, idx)
            if not is_valid:
                input_rejects.append(
                    {
                        "row_number": str(idx),
                        "invoice_id": row.get("invoice_id", "").strip(),
                        "reason_code": reason,
                        "raw_payload": str(row),
                    }
                )
                continue
            invoices.append(
                InvoiceRecord(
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
            )
    return invoices, input_rejects


def _init_db(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS processed_invoices (
            invoice_id TEXT PRIMARY KEY,
            vendor_id TEXT NOT NULL,
            po_number TEXT NOT NULL,
            subtotal REAL NOT NULL,
            tax_amount REAL NOT NULL,
            total_amount REAL NOT NULL,
            processed_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _capture_failure_screenshot(invoice_id: str, attempt: int, error_code: str, message: str) -> str:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    artifact = SCREENSHOT_DIR / f"{invoice_id}_attempt{attempt}_{error_code}.txt"
    artifact.write_text(
        "\n".join(
            [
                "SIMULATED_FAILURE_CAPTURE",
                f"invoice_id={invoice_id}",
                f"attempt={attempt}",
                f"error_code={error_code}",
                f"message={message}",
                f"captured_at={utc_now()}",
            ]
        ),
        encoding="utf-8",
    )
    return str(artifact)


def _simulate_system_instability(invoice: InvoiceRecord, attempt: int) -> None:
    # Simulate intermittent runtime instability for retry-path validation.
    if invoice.invoice_id == "INV-002" and attempt == 1:
        raise TimeoutError("Portal response timeout while committing transaction")


def _classify_exception(error_code: str) -> str:
    if error_code in {"SYSTEM_TIMEOUT", "SYSTEM_FAILURE", "MAX_RETRY_EXCEEDED"}:
        return "SystemException"
    return "BusinessException"


def _elapsed_ms(start: float) -> int:
    return max(1, int((time.perf_counter() - start) * 1000))


def run_pipeline(environment: str | None = None, invoice_file: Path | None = None) -> Dict:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    run_id = f"run-{uuid4().hex[:12]}"
    orchestrator = load_orchestrator_settings(environment)
    max_retries = int(orchestrator["queue"]["max_retries"])
    retry_delay_ms = int(orchestrator["queue"]["retry_delay_ms"])

    vendor_master = _read_vendor_master(VENDOR_FILE)
    po_master = _read_po_master(PO_FILE)
    invoices, input_rejects = _read_invoices(invoice_file or INVOICE_FILE)
    seen_invoice_ids: Set[str] = set()

    processed_rows: List[Dict[str, str]] = []
    exceptions: List[Dict[str, str]] = []
    transaction_logs: List[Dict[str, str]] = []
    exception_counter: Counter = Counter()
    business_exception_count = 0
    system_exception_count = 0
    retried_transactions = 0
    max_retry_reached_count = 0
    total_attempts = 0
    total_duration_ms = 0

    conn = _init_db(DB_PATH)
    try:
        for invoice in invoices:
            correlation_id = f"{run_id}:{invoice.invoice_id}"
            transaction_complete = False
            attempt = 1
            while attempt <= max_retries + 1 and not transaction_complete:
                start = time.perf_counter()
                timestamp = utc_now()
                total_attempts += 1
                screenshot_path = ""
                try:
                    _simulate_system_instability(invoice, attempt)
                    result = run_all_rules(invoice, vendor_master, po_master, seen_invoice_ids)
                    elapsed = _elapsed_ms(start)
                    total_duration_ms += elapsed

                    if result.is_valid:
                        seen_invoice_ids.add(invoice.invoice_id)
                        conn.execute(
                            """
                            INSERT OR REPLACE INTO processed_invoices
                            (invoice_id, vendor_id, po_number, subtotal, tax_amount, total_amount, processed_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                invoice.invoice_id,
                                invoice.vendor_id,
                                invoice.po_number,
                                invoice.subtotal,
                                invoice.tax_amount,
                                invoice.total_amount,
                                timestamp,
                            ),
                        )
                        processed_rows.append(
                            {
                                "run_id": run_id,
                                "correlation_id": correlation_id,
                                "invoice_id": invoice.invoice_id,
                                "vendor_id": invoice.vendor_id,
                                "po_number": invoice.po_number,
                                "subtotal": f"{invoice.subtotal:.2f}",
                                "tax_amount": f"{invoice.tax_amount:.2f}",
                                "total_amount": f"{invoice.total_amount:.2f}",
                                "status": "SUCCESS",
                                "processed_at": timestamp,
                            }
                        )
                        transaction_logs.append(
                            {
                                "run_id": run_id,
                                "correlation_id": correlation_id,
                                "timestamp": timestamp,
                                "process_name": orchestrator["process_name"],
                                "process_version": orchestrator["process_version"],
                                "invoice_id": invoice.invoice_id,
                                "attempt": str(attempt),
                                "status": "SUCCESS",
                                "exception_type": "",
                                "error_code": "",
                                "message": "Transaction processed",
                                "screenshot_path": "",
                                "duration_ms": str(elapsed),
                            }
                        )
                        transaction_complete = True
                        continue

                    seen_invoice_ids.add(invoice.invoice_id)
                    error_code = result.code or "BUSINESS_RULE_FAILED"
                    message = result.message or "Business rule validation failed"
                    exception_type = _classify_exception(error_code)
                    screenshot_path = _capture_failure_screenshot(invoice.invoice_id, attempt, error_code, message)
                    transaction_logs.append(
                        {
                            "run_id": run_id,
                            "correlation_id": correlation_id,
                            "timestamp": timestamp,
                            "process_name": orchestrator["process_name"],
                            "process_version": orchestrator["process_version"],
                            "invoice_id": invoice.invoice_id,
                            "attempt": str(attempt),
                            "status": "BUSINESS_EXCEPTION",
                            "exception_type": exception_type,
                            "error_code": error_code,
                            "message": message,
                            "screenshot_path": screenshot_path,
                            "duration_ms": str(elapsed),
                        }
                    )
                    exception_counter[error_code] += 1
                    business_exception_count += 1
                    exceptions.append(
                        {
                            "run_id": run_id,
                            "correlation_id": correlation_id,
                            "invoice_id": invoice.invoice_id,
                            "vendor_id": invoice.vendor_id,
                            "po_number": invoice.po_number,
                            "error_code": error_code,
                            "error_message": message,
                            "exception_type": exception_type,
                            "attempts": attempt,
                            "screenshot_path": screenshot_path,
                            "queued_at": timestamp,
                        }
                    )
                    transaction_complete = True
                except Exception as exc:  # System exception path with retry policy.
                    elapsed = _elapsed_ms(start)
                    total_duration_ms += elapsed
                    error_code = "SYSTEM_TIMEOUT" if isinstance(exc, TimeoutError) else "SYSTEM_FAILURE"
                    message = str(exc)
                    screenshot_path = _capture_failure_screenshot(invoice.invoice_id, attempt, error_code, message)
                    system_exception_count += 1
                    if attempt <= max_retries:
                        retried_transactions += 1
                        transaction_logs.append(
                            {
                                "run_id": run_id,
                                "correlation_id": correlation_id,
                                "timestamp": timestamp,
                                "process_name": orchestrator["process_name"],
                                "process_version": orchestrator["process_version"],
                                "invoice_id": invoice.invoice_id,
                                "attempt": str(attempt),
                                "status": "RETRY_SCHEDULED",
                                "exception_type": "SystemException",
                                "error_code": error_code,
                                "message": message,
                                "screenshot_path": screenshot_path,
                                "duration_ms": str(elapsed),
                            }
                        )
                        attempt += 1
                        time.sleep(retry_delay_ms / 1000)
                        continue

                    max_retry_reached_count += 1
                    exception_counter["MAX_RETRY_EXCEEDED"] += 1
                    transaction_logs.append(
                        {
                            "run_id": run_id,
                            "correlation_id": correlation_id,
                            "timestamp": timestamp,
                            "process_name": orchestrator["process_name"],
                            "process_version": orchestrator["process_version"],
                            "invoice_id": invoice.invoice_id,
                            "attempt": str(attempt),
                            "status": "SYSTEM_EXCEPTION",
                            "exception_type": "SystemException",
                            "error_code": "MAX_RETRY_EXCEEDED",
                            "message": message,
                            "screenshot_path": screenshot_path,
                            "duration_ms": str(elapsed),
                        }
                    )
                    exceptions.append(
                        {
                            "run_id": run_id,
                            "correlation_id": correlation_id,
                            "invoice_id": invoice.invoice_id,
                            "vendor_id": invoice.vendor_id,
                            "po_number": invoice.po_number,
                            "error_code": "MAX_RETRY_EXCEEDED",
                            "error_message": message,
                            "exception_type": "SystemException",
                            "attempts": attempt,
                            "screenshot_path": screenshot_path,
                            "queued_at": timestamp,
                        }
                    )
                    transaction_complete = True

        conn.commit()
    finally:
        conn.close()

    avg_attempts = round(total_attempts / len(invoices), 2) if invoices else 0.0
    avg_processing_ms = round(total_duration_ms / total_attempts, 2) if total_attempts else 0.0
    success_rate_pct = round((len(processed_rows) / len(invoices)) * 100, 2) if invoices else 0.0
    exception_rate_pct = round((len(exceptions) / len(invoices)) * 100, 2) if invoices else 0.0
    source_total = len(invoices) + len(input_rejects)
    input_reject_rate_pct = round((len(input_rejects) / source_total) * 100, 2) if source_total else 0.0
    sla_breaches: List[str] = []
    if avg_processing_ms > float(orchestrator["sla"]["max_avg_processing_ms"]):
        sla_breaches.append(
            f"avg_processing_ms {avg_processing_ms} > {orchestrator['sla']['max_avg_processing_ms']}"
        )
    if exception_rate_pct > float(orchestrator["sla"]["max_exception_rate_pct"]):
        sla_breaches.append(
            f"exception_rate_pct {exception_rate_pct} > {orchestrator['sla']['max_exception_rate_pct']}"
        )
    if max_retry_reached_count > int(orchestrator["sla"]["max_retry_exhausted"]):
        sla_breaches.append(
            f"max_retry_reached_count {max_retry_reached_count} > {orchestrator['sla']['max_retry_exhausted']}"
        )

    kpis = {
        "success_rate_pct": success_rate_pct,
        "exception_rate_pct": exception_rate_pct,
        "business_exception_count": business_exception_count,
        "system_exception_count": system_exception_count,
        "retried_transactions": retried_transactions,
        "max_retry_reached_count": max_retry_reached_count,
        "avg_attempts_per_transaction": avg_attempts,
        "avg_processing_ms": avg_processing_ms,
        "input_reject_count": len(input_rejects),
        "input_reject_rate_pct": input_reject_rate_pct,
        "sla_breach_count": len(sla_breaches),
        "sla_breach": len(sla_breaches) > 0,
        "sla_breaches": sla_breaches,
    }

    summary = {
        "run_id": run_id,
        "run_timestamp": utc_now(),
        "process_name": orchestrator["process_name"],
        "process_version": orchestrator["process_version"],
        "environment": orchestrator["environment"],
        "robot_name": orchestrator["robot"]["name"],
        "machine_name": orchestrator["robot"]["machine"],
        "total_records": len(invoices),
        "source_records": source_total,
        "input_rejects": len(input_rejects),
        "successful": len(processed_rows),
        "exceptions": len(exceptions),
        "kpis": kpis,
    }

    write_processed_csv(OUTPUT_DIR / "processed_invoices.csv", processed_rows)
    write_input_rejects_csv(OUTPUT_DIR / "input_rejects.csv", input_rejects)
    write_json(
        OUTPUT_DIR / "exception_queue.json",
        {
            "run_id": run_id,
            "queue_name": orchestrator["queue"]["name"],
            "priority": orchestrator["queue"]["priority"],
            "retry_policy": {"max_retries": max_retries, "retry_delay_ms": retry_delay_ms},
            "items": exceptions,
        },
    )
    write_transaction_log_csv(LOG_DIR / "transaction_log.csv", transaction_logs)
    write_json(OUTPUT_DIR / "run_summary.json", summary)
    write_run_report(OUTPUT_DIR / "run_report.md", summary, dict(exception_counter), kpis)
    append_daily_batch_summary(
        OUTPUT_DIR / "daily_batch_summary.csv",
        {
            "run_date": summary["run_timestamp"][:10],
            "run_timestamp": summary["run_timestamp"],
            "run_id": summary["run_id"],
            "environment": summary["environment"],
            "process_name": summary["process_name"],
            "process_version": summary["process_version"],
            "source_records": str(summary["source_records"]),
            "total_records": str(summary["total_records"]),
            "input_rejects": str(summary["input_rejects"]),
            "successful": str(summary["successful"]),
            "exceptions": str(summary["exceptions"]),
            "success_rate_pct": str(kpis["success_rate_pct"]),
            "exception_rate_pct": str(kpis["exception_rate_pct"]),
            "input_reject_rate_pct": str(kpis["input_reject_rate_pct"]),
            "sla_breach_count": str(kpis["sla_breach_count"]),
            "sla_breach": str(kpis["sla_breach"]),
        },
    )

    return summary
