from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

class InvoicePatch(BaseModel):
    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    currency: str = "INR"
    subtotal: Optional[str] = None
    cgst: Optional[str] = None
    sgst: Optional[str] = None
    igst: Optional[str] = None
    total_tax: Optional[str] = None
    total_amount: Optional[str] = None
    gstin: Optional[str] = None

class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    original_filename: str
    vendor_name: Optional[str]
    invoice_number: Optional[str]
    invoice_date: Optional[str]
    total_amount: Optional[float]
    processing_status: str
    submission_status: str
    created_at: str | None = None
