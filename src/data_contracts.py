from datetime import datetime
from typing import Dict, Tuple

ALLOWED_CURRENCIES = {"CAD", "USD"}
ALLOWED_PROVINCES = {"ON", "BC", "AB", "QC"}


def _is_valid_date(value: str) -> bool:
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_invoice_row(row: Dict[str, str], row_number: int) -> Tuple[bool, str]:
    required_fields = [
        "invoice_id",
        "vendor_id",
        "po_number",
        "province",
        "subtotal",
        "tax_amount",
        "total_amount",
        "currency",
        "invoice_date",
    ]
    for field in required_fields:
        if not row.get(field, "").strip():
            return False, f"MISSING_FIELD:{field}"

    if row["province"].strip() not in ALLOWED_PROVINCES:
        return False, "INVALID_PROVINCE"

    if row["currency"].strip() not in ALLOWED_CURRENCIES:
        return False, "INVALID_CURRENCY"

    try:
        subtotal = float(row["subtotal"])
        tax_amount = float(row["tax_amount"])
        total_amount = float(row["total_amount"])
    except ValueError:
        return False, "INVALID_NUMERIC"

    if subtotal < 0 or tax_amount < 0 or total_amount < 0:
        return False, "NEGATIVE_AMOUNT"

    if abs((subtotal + tax_amount) - total_amount) > 0.05:
        return False, "TOTAL_MISMATCH"

    if not _is_valid_date(row["invoice_date"].strip()):
        return False, "INVALID_DATE_FORMAT"

    return True, "OK"
