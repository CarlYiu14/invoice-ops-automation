import argparse
import json
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from src.config import OUTPUT_DIR
from src.reporter import utc_now, write_json

INCIDENT_TEMPLATES = {
    "custom": {},
    "timeout-incident": {
        "error_code": "SYSTEM_TIMEOUT,MAX_RETRY_EXCEEDED",
        "apply_replay": False,
        "apply_cleanup": False,
        "skip_cleanup": False,
    },
    "data-quality-incident": {
        "error_code": "UNKNOWN_VENDOR,UNKNOWN_PO,TAX_MISMATCH,MISSING_FIELD,INVALID_CURRENCY,INVALID_PROVINCE",
        "apply_replay": False,
        "apply_cleanup": False,
        "skip_cleanup": True,
    },
}


def _run_command(args: list[str]) -> dict:
    completed = subprocess.run(args, capture_output=True, text=True, check=True)
    return {
        "command": " ".join(args),
        "return_code": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
    }


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run incident triage, replay, and cleanup as one playbook.")
    parser.add_argument(
        "--incident-type",
        choices=["custom", "timeout-incident", "data-quality-incident"],
        default="custom",
        help="Playbook template that preloads triage strategy.",
    )
    parser.add_argument("--run-id", default="", help="Target run_id. If omitted, uses latest run summary.")
    parser.add_argument("--error-code", default="", help="Replay filter by error code(s).")
    parser.add_argument("--batch-date", default="", help="Replay filter by batch date(s).")
    parser.add_argument("--invoice-id", default="", help="Replay filter by invoice id(s).")
    parser.add_argument("--apply-replay", action="store_true", help="Apply replay actions instead of dry-run.")
    parser.add_argument("--apply-cleanup", action="store_true", help="Apply cleanup instead of dry-run.")
    parser.add_argument("--skip-cleanup", action="store_true", help="Skip cleanup stage.")
    parser.add_argument(
        "--output-file",
        default=str(OUTPUT_DIR / "incident_playbook_report.json"),
        help="Destination report path.",
    )
    args = parser.parse_args()
    template = INCIDENT_TEMPLATES[args.incident_type]

    resolved_error_code = args.error_code or template.get("error_code", "")
    resolved_apply_replay = args.apply_replay or bool(template.get("apply_replay", False))
    resolved_apply_cleanup = args.apply_cleanup or bool(template.get("apply_cleanup", False))
    resolved_skip_cleanup = args.skip_cleanup or bool(template.get("skip_cleanup", False))

    playbook_id = f"playbook-{uuid4().hex[:12]}"
    lookup_report_file = OUTPUT_DIR / f"run_lookup_report_{playbook_id}.json"

    lookup_cmd = [sys.executable, "-m", "scripts.run_lookup", "--output-file", str(lookup_report_file)]
    if args.run_id:
        lookup_cmd.extend(["--run-id", args.run_id])
    lookup_stage = _run_command(lookup_cmd)
    lookup_report = _load_json(lookup_report_file)
    run_id = str(lookup_report.get("run_id", "")).strip()
    if not run_id:
        raise ValueError("Unable to resolve run_id from run lookup stage")

    replay_cmd = [sys.executable, "-m", "scripts.queue_replay"]
    if resolved_error_code:
        replay_cmd.extend(["--error-code", resolved_error_code])
    if args.batch_date:
        replay_cmd.extend(["--batch-date", args.batch_date])
    if args.invoice_id:
        replay_cmd.extend(["--invoice-id", args.invoice_id])
    if not resolved_apply_replay:
        replay_cmd.append("--dry-run")
    replay_stage = _run_command(replay_cmd)
    replay_report = _load_json(OUTPUT_DIR / "queue_replay_report.json")

    cleanup_stage = {"skipped": resolved_skip_cleanup}
    cleanup_report = {}
    if not resolved_skip_cleanup:
        cleanup_cmd = [sys.executable, "-m", "scripts.cleanup_artifacts", "--run-id", run_id]
        if not resolved_apply_cleanup:
            cleanup_cmd.append("--dry-run")
        cleanup_stage = _run_command(cleanup_cmd)
        cleanup_report = _load_json(OUTPUT_DIR / "cleanup_report.json")

    final_report = {
        "playbook_id": playbook_id,
        "executed_at": utc_now(),
        "run_id": run_id,
        "incident_type": args.incident_type,
        "modes": {
            "replay_mode": "apply" if resolved_apply_replay else "dry-run",
            "cleanup_mode": "apply" if resolved_apply_cleanup else "dry-run",
            "cleanup_skipped": resolved_skip_cleanup,
        },
        "resolved_parameters": {
            "error_code": resolved_error_code,
            "batch_date": args.batch_date,
            "invoice_id": args.invoice_id,
        },
        "stages": {
            "lookup": lookup_stage,
            "replay": replay_stage,
            "cleanup": cleanup_stage,
        },
        "artifacts": {
            "lookup_report": str(lookup_report_file),
            "replay_report": str(OUTPUT_DIR / "queue_replay_report.json"),
            "cleanup_report": str(OUTPUT_DIR / "cleanup_report.json") if not resolved_skip_cleanup else "",
        },
        "summaries": {
            "lookup": {
                "transaction_log_matches_count": lookup_report.get("transaction_log_matches_count", 0),
                "queue_matches_count": lookup_report.get("queue_matches_count", 0),
                "processed_matches_count": lookup_report.get("processed_matches_count", 0),
            },
            "replay": {
                "selected_items": replay_report.get("selected_items", 0),
                "replay_success_count": replay_report.get("replay_success_count", 0),
                "replay_failed_count": replay_report.get("replay_failed_count", 0),
            },
            "cleanup": cleanup_report,
        },
    }
    write_json(Path(args.output_file), final_report)
    print(
        "Incident playbook complete. "
        f"Type={args.incident_type} RunId={run_id} ReplayMode={final_report['modes']['replay_mode']} "
        f"CleanupMode={final_report['modes']['cleanup_mode']} "
        f"CleanupSkipped={final_report['modes']['cleanup_skipped']}"
    )


if __name__ == "__main__":
    main()
