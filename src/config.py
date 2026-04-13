import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "input"
OUTPUT_DIR = BASE_DIR / "data" / "output"
DB_PATH = OUTPUT_DIR / "automation.db"
SCREENSHOT_DIR = OUTPUT_DIR / "failure_screenshots"
LOG_DIR = OUTPUT_DIR / "logs"

INVOICE_FILE = INPUT_DIR / "invoices.csv"
VENDOR_FILE = INPUT_DIR / "vendor_master.csv"
PO_FILE = INPUT_DIR / "po_master.csv"
ORCHESTRATOR_SETTINGS_FILE = BASE_DIR / "config" / "orchestrator_settings.json"
ORCHESTRATOR_SETTINGS_DIR = BASE_DIR / "config"

AMOUNT_TOLERANCE = 1.00
TAX_TOLERANCE = 0.02

EXPECTED_TAX_RATES = {
    "ON": 0.13,
    "BC": 0.12,
    "AB": 0.05,
    "QC": 0.14975,
}

DEFAULT_ORCHESTRATOR_SETTINGS = {
    "process_name": "InvoiceOpsValidation",
    "process_version": "1.0.0",
    "environment": "prod-sim",
    "robot": {"name": "BOT-DEFAULT", "machine": "VM-DEFAULT"},
    "queue": {"name": "invoice-validation-exceptions", "priority": "Normal", "max_retries": 1, "retry_delay_ms": 100},
    "logging": {"level": "INFO", "persist_transaction_logs": True},
    "alerts": {"raise_on_system_exception": True},
    "sla": {"max_avg_processing_ms": 1500, "max_exception_rate_pct": 10.0, "max_retry_exhausted": 0},
}


def _resolve_settings_file(environment: str | None) -> Path:
    if environment:
        env_file = ORCHESTRATOR_SETTINGS_DIR / f"orchestrator.{environment}.json"
        if env_file.exists():
            return env_file
    return ORCHESTRATOR_SETTINGS_FILE


def load_orchestrator_settings(environment: str | None = None) -> dict:
    settings_file = _resolve_settings_file(environment)
    if not settings_file.exists():
        return DEFAULT_ORCHESTRATOR_SETTINGS

    with settings_file.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    merged = DEFAULT_ORCHESTRATOR_SETTINGS.copy()
    for key in ("robot", "queue", "logging", "alerts", "sla"):
        merged[key] = {**DEFAULT_ORCHESTRATOR_SETTINGS[key], **payload.get(key, {})}
    for key, value in payload.items():
        if key not in merged:
            merged[key] = value
    for scalar_key in ("process_name", "process_version", "environment"):
        if scalar_key in payload:
            merged[scalar_key] = payload[scalar_key]
    return merged
