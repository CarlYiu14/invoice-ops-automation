from typing import Dict, Set

from .config import AMOUNT_TOLERANCE, EXPECTED_TAX_RATES, TAX_TOLERANCE
from .models import InvoiceRecord, ValidationResult


def validate_required_fields(invoice: InvoiceRecord) -> ValidationResult:
    required = {
        "invoice_id": invoice.invoice_id,
        "vendor_id": invoice.vendor_id,
        "po_number": invoice.po_number,
        "province": invoice.province,
        "currency": invoice.currency,
        "invoice_date": invoice.invoice_date,
    }
    missing = [name for name, value in required.items() if not str(value).strip()]
    if missing:
        return ValidationResult(False, "MISSING_FIELD", f"Missing fields: {', '.join(missing)}")
    return ValidationResult(True)


def validate_vendor_exists(invoice: InvoiceRecord, vendor_master: Set[str]) -> ValidationResult:
    if invoice.vendor_id not in vendor_master:
        return ValidationResult(False, "UNKNOWN_VENDOR", f"Vendor {invoice.vendor_id} not found")
    return ValidationResult(True)


def validate_po_exists(invoice: InvoiceRecord, po_master: Dict[str, float]) -> ValidationResult:
    if invoice.po_number not in po_master:
        return ValidationResult(False, "UNKNOWN_PO", f"PO {invoice.po_number} not found")
    return ValidationResult(True)


def validate_duplicate_invoice(invoice: InvoiceRecord, seen_invoice_ids: Set[str]) -> ValidationResult:
    if invoice.invoice_id in seen_invoice_ids:
        return ValidationResult(False, "DUPLICATE_INVOICE", f"Duplicate invoice id {invoice.invoice_id}")
    return ValidationResult(True)


def validate_amount_vs_po(invoice: InvoiceRecord, po_master: Dict[str, float]) -> ValidationResult:
    po_amount = po_master[invoice.po_number]
    delta = abs(invoice.subtotal - po_amount)
    if delta > AMOUNT_TOLERANCE:
        return ValidationResult(
            False,
            "AMOUNT_MISMATCH",
            f"Subtotal {invoice.subtotal:.2f} does not match PO {po_amount:.2f}",
        )
    return ValidationResult(True)


def validate_tax(invoice: InvoiceRecord) -> ValidationResult:
    if invoice.province not in EXPECTED_TAX_RATES:
        return ValidationResult(False, "UNSUPPORTED_REGION", f"Unsupported province {invoice.province}")

    expected_tax = round(invoice.subtotal * EXPECTED_TAX_RATES[invoice.province], 2)
    if abs(invoice.tax_amount - expected_tax) > TAX_TOLERANCE:
        return ValidationResult(
            False,
            "TAX_MISMATCH",
            f"Tax {invoice.tax_amount:.2f} differs from expected {expected_tax:.2f}",
        )
    return ValidationResult(True)


def run_all_rules(
    invoice: InvoiceRecord,
    vendor_master: Set[str],
    po_master: Dict[str, float],
    seen_invoice_ids: Set[str],
) -> ValidationResult:
    rules = [
        validate_required_fields(invoice),
        validate_vendor_exists(invoice, vendor_master),
        validate_po_exists(invoice, po_master),
        validate_duplicate_invoice(invoice, seen_invoice_ids),
    ]
    for result in rules:
        if not result.is_valid:
            return result

    amount_result = validate_amount_vs_po(invoice, po_master)
    if not amount_result.is_valid:
        return amount_result

    return validate_tax(invoice)
