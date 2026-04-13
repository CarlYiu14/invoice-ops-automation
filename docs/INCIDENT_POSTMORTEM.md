# Incident Postmortem

## Incident Title
Repeated `MAX_RETRY_EXCEEDED` escalations on transaction commit step

## Summary
Multiple transactions reached retry exhaustion due to portal timeout behavior during commit operations. Queue volume increased and SLA breach was triggered on retry exhaustion threshold.

## Impact
- Increased queue backlog in exception processing.
- SLA breach on `max_retry_exhausted` objective.
- Delayed transaction completion for affected batch.

## Timeline (UTC)
- 09:00 - Batch started with standard production profile.
- 09:03 - First `SYSTEM_TIMEOUT` logged in transaction log.
- 09:04 - Retry attempts executed and exhausted.
- 09:05 - `MAX_RETRY_EXCEEDED` items added to queue.
- 09:07 - Incident flagged through run summary KPI breach.
- 09:20 - Support triage initiated and replay plan drafted.

## Root Cause
The upstream portal had unstable response latency beyond configured retry interval, causing repeated commit timeouts.

## Corrective Actions
1. Increase retry delay for production profile.
2. Add jitter-based backoff strategy for repeated timeouts.
3. Add portal health pre-check before transaction loop.
4. Prioritize replay by `SYSTEM_TIMEOUT` error code after stabilization.

## Preventive Actions
- Monitor timeout trends from `transaction_log.csv`.
- Add alert threshold for system exception ratio.
- Run quarterly resilience simulation for retry profile calibration.
