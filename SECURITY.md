# Security Guidance

## Scope
This repository uses synthetic data for demonstration. The same controls are defined as baseline standards for production-style automation projects.

## Data Handling Principles
- Do not store personally identifiable information (PII) in source control.
- Keep all runtime artifacts in `data/output` and exclude sensitive variants from commits.
- Treat logs and screenshots as potentially sensitive operational data.

## Access Control
- Restrict write access to automation configuration and script directories.
- Separate operator and developer privileges when running replay or cleanup scripts.

## Secret Management
- No secrets are committed in this repository.
- If external systems are added, use environment variables or a secure secret manager.

## Operational Controls
- Use `run_id` and `correlation_id` for traceability during incident investigations.
- Use dry-run replay mode before applying correction batches in production environments.

## Vulnerability Response
- Document security-relevant incidents in a postmortem.
- Rotate credentials immediately if accidental secret exposure occurs.
