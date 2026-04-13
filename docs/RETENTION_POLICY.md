# Artifact Retention Policy

## Objective
Define retention and cleanup expectations for generated automation artifacts.

## Retention Windows
- `run_summary.json`, `run_report.md`: keep latest run plus archived snapshots as needed.
- `logs/transaction_log.csv`: retain 30 days in active workspace.
- `failure_screenshots/*`: retain 14 days.
- `queue_replay_report.json`: retain 30 days.
- `benchmark/*` and benchmark reports: retain 14 days unless needed for performance baselines.

## Cleanup Procedure
Use cleanup automation:

```bash
python -m scripts.cleanup_artifacts --older-than-days 14 --dry-run
python -m scripts.cleanup_artifacts --older-than-days 14
python -m scripts.cleanup_artifacts --run-id "run-937715f521e1" --dry-run
```

## Governance Notes
- Run cleanup in dry-run mode before destructive execution.
- Preserve artifacts for active incidents and audits.
- Document cleanup execution in operational logs if used in production contexts.
