import argparse
import json
from pathlib import Path

from src.config import BASE_DIR

REQUIRED_TOP_LEVEL = {"process_name", "process_version", "environment", "robot", "queue", "logging", "alerts", "sla"}
REQUIRED_ROBOT = {"name", "machine"}
REQUIRED_QUEUE = {"name", "priority", "max_retries", "retry_delay_ms"}
REQUIRED_LOGGING = {"level", "persist_transaction_logs"}
REQUIRED_ALERTS = {"raise_on_system_exception"}
REQUIRED_SLA = {"max_avg_processing_ms", "max_exception_rate_pct", "max_retry_exhausted"}


def _read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _missing_keys(payload: dict, required: set[str]) -> list[str]:
    return sorted(list(required - set(payload.keys())))


def _validate_single(path: Path) -> list[str]:
    payload = _read_json(path)
    errors: list[str] = []

    top_missing = _missing_keys(payload, REQUIRED_TOP_LEVEL)
    if top_missing:
        errors.append(f"{path.name}: missing top-level keys: {', '.join(top_missing)}")
        return errors

    nested_specs = [
        ("robot", REQUIRED_ROBOT),
        ("queue", REQUIRED_QUEUE),
        ("logging", REQUIRED_LOGGING),
        ("alerts", REQUIRED_ALERTS),
        ("sla", REQUIRED_SLA),
    ]
    for section, required in nested_specs:
        if not isinstance(payload.get(section), dict):
            errors.append(f"{path.name}: section '{section}' must be an object")
            continue
        missing = _missing_keys(payload[section], required)
        if missing:
            errors.append(f"{path.name}: missing {section} keys: {', '.join(missing)}")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate orchestrator configuration files.")
    parser.add_argument(
        "--config-dir",
        default=str(BASE_DIR / "config"),
        help="Configuration directory path.",
    )
    args = parser.parse_args()

    config_dir = Path(args.config_dir)
    files = sorted(config_dir.glob("orchestrator*.json"))
    if not files:
        raise FileNotFoundError(f"No orchestrator config files found in {config_dir}")

    all_errors: list[str] = []
    for file in files:
        all_errors.extend(_validate_single(file))

    if all_errors:
        for err in all_errors:
            print(f"[ERROR] {err}")
        raise SystemExit(1)

    print(f"Config validation passed for {len(files)} file(s).")


if __name__ == "__main__":
    main()
