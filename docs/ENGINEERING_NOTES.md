# Engineering Notes

## Design Trade-offs
- Prioritized traceability (`run_id`, `correlation_id`) over minimal output size to support incident diagnostics.
- Chose deterministic rule evaluation order to simplify root-cause analysis.
- Kept replay and cleanup as independent scripts, then composed them in playbook mode for flexibility.

## Implementation Lessons
- Data contract validation at ingestion reduces downstream noise in exception metrics.
- Dry-run defaults prevent accidental destructive operations during triage.
- Lightweight config validation catches profile drift earlier than runtime checks.

## What Improved Most Across Versions
- v2.0-v2.2: core reliability and governance (retry policy, SLA, data contracts).
- v2.3-v2.5: operational maturity (traceability, cleanup controls, integration tests).
- v2.6-v2.8: incident ergonomics and reviewer readiness (playbook templates, catalogs, validation).
