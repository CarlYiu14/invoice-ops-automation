from dataclasses import dataclass
from typing import Optional


@dataclass
class InvoiceRecord:
    invoice_id: str
    vendor_id: str
    po_number: str
    province: str
    subtotal: float
    tax_amount: float
    total_amount: float
    currency: str
    invoice_date: str


@dataclass
class ValidationResult:
    is_valid: bool
    code: Optional[str] = None
    message: Optional[str] = None
