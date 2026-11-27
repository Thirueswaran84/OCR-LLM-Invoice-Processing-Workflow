import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Numeric
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

def now_utc():
    return datetime.now(timezone.utc)

class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    vendor_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    invoice_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    invoice_date: Mapped[str | None] = mapped_column(String(30), nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(30), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    subtotal: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    cgst: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    sgst: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    igst: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    total_tax: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    total_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    gstin: Mapped[str | None] = mapped_column(String(15), nullable=True)
    raw_ocr_text: Mapped[str] = mapped_column(Text, default="")
    extracted_json: Mapped[str] = mapped_column(Text, default="{}")
    validation_json: Mapped[str] = mapped_column(Text, default="[]")
    processing_status: Mapped[str] = mapped_column(String(40), default="needs_review")
    submission_status: Mapped[str] = mapped_column(String(40), default="not_submitted")
    ocr_engine: Mapped[str] = mapped_column(String(40), default="none")
    llm_model: Mapped[str | None] = mapped_column(String(160), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
