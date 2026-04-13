# Exception Handling Matrix

| Error Code | Exception Type | Description | Operational Action |
|---|---|---|---|
| `MISSING_FIELD` | BusinessException | Mandatory attributes missing from source record | Return to source owner for data correction |
| `UNKNOWN_VENDOR` | BusinessException | Vendor key not present in approved vendor master | Initiate vendor mapping update or reject transaction |
| `UNKNOWN_PO` | BusinessException | PO reference unresolved in PO master | Validate procurement reference and reprocess |
| `DUPLICATE_INVOICE` | BusinessException | Duplicate invoice identifier detected in run scope | Place on hold and perform duplicate analysis |
| `AMOUNT_MISMATCH` | BusinessException | Subtotal not within configured PO tolerance | Validate pricing and approval details |
| `TAX_MISMATCH` | BusinessException | Tax amount inconsistent with jurisdiction rule | Validate tax treatment and source calculation |
| `UNSUPPORTED_REGION` | BusinessException | Jurisdiction not configured for tax model | Extend rule configuration or route for manual handling |
| `SYSTEM_TIMEOUT` | SystemException | Timeout during transaction execution | Retry according to queue policy |
| `SYSTEM_FAILURE` | SystemException | Unhandled runtime error during execution | Retry and escalate if repeated |
| `MAX_RETRY_EXCEEDED` | SystemException | Retry ceiling reached without successful completion | Raise operational incident and route to support |
