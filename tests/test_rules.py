import unittest

from src.models import InvoiceRecord
from src.rules import (
    run_all_rules,
    validate_duplicate_invoice,
    validate_tax,
)


def sample_invoice(**overrides):
    payload = {
        "invoice_id": "INV-001",
        "vendor_id": "V-100",
        "po_number": "PO-100",
        "province": "ON",
        "subtotal": 100.0,
        "tax_amount": 13.0,
        "total_amount": 113.0,
        "currency": "CAD",
        "invoice_date": "2026-03-01",
    }
    payload.update(overrides)
    return InvoiceRecord(**payload)


class RuleTests(unittest.TestCase):
    def test_tax_validation_detects_mismatch(self):
        invoice = sample_invoice(tax_amount=20.0)
        result = validate_tax(invoice)
        self.assertFalse(result.is_valid)
        self.assertEqual(result.code, "TAX_MISMATCH")

    def test_duplicate_invoice_detection(self):
        invoice = sample_invoice()
        seen = {"INV-001"}
        result = validate_duplicate_invoice(invoice, seen)
        self.assertFalse(result.is_valid)
        self.assertEqual(result.code, "DUPLICATE_INVOICE")

    def test_full_rule_pass(self):
        invoice = sample_invoice()
        vendor_master = {"V-100"}
        po_master = {"PO-100": 100.0}
        result = run_all_rules(invoice, vendor_master, po_master, set())
        self.assertTrue(result.is_valid)


if __name__ == "__main__":
    unittest.main()
