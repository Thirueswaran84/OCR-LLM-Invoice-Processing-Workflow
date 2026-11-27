
import json
import logging
import uuid
import mimetypes

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc

from .config import settings
from .logging_config import configure_logging
from .database import Base, engine, get_db
from .models import Invoice
from .schemas import InvoicePatch
from .services.ocr import extract_text
from .services.extraction import extract_invoice
from .services.validation import validate_invoice


# Configure centralized structured JSON logging
configure_logging()
logger = logging.getLogger(__name__)


# Initialize application directories and database tables
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.upload_dir.mkdir(parents=True, exist_ok=True)

Base.metadata.create_all(bind=engine)


# Initialize FastAPI application
app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Local invoice OCR + LLM workflow API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


def serialize(row: Invoice):
    data = {
        c.name: getattr(row, c.name)
        for c in Invoice.__table__.columns
    }

    data["extracted"] = json.loads(row.extracted_json or "{}")
    data["validation"] = json.loads(row.validation_json or "[]")

    for k in ("created_at", "updated_at"):
        data[k] = getattr(row, k).isoformat() if getattr(row, k) else None

    return data


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "llm_enabled": settings.llm_enabled,
        "llm_provider": "Groq",
        "llm_model": settings.groq_model if settings.llm_enabled else None
    }


@app.post("/api/invoices")
async def upload_invoice(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    suffix = Path(file.filename or "").suffix.lower()

    if suffix not in {".pdf", ".png", ".jpg", ".jpeg"}:
        raise HTTPException(
            415,
            "Only PDF, PNG, JPG and JPEG files are supported."
        )

    content = await file.read()

    if not content:
        raise HTTPException(400, "Uploaded file is empty.")

    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            413,
            f"File exceeds {settings.max_upload_mb} MB limit."
        )

    # Check basic file signatures rather than trusting the browser-provided MIME type.
    signatures = {
        ".pdf": content.startswith(b"%PDF"),
        ".png": content.startswith(b"\x89PNG"),
        ".jpg": content.startswith(b"\xff\xd8"),
        ".jpeg": content.startswith(b"\xff\xd8")
    }

    if not signatures[suffix]:
        raise HTTPException(
            415,
            "File content does not match its extension."
        )

    stored = f"{uuid.uuid4()}{suffix}"
    path = settings.upload_dir / stored
    path.write_bytes(content)

    row = Invoice(
        original_filename=Path(file.filename or "invoice").name,
        stored_filename=stored,
        mime_type=(
            file.content_type
            or mimetypes.guess_type(file.filename or "")[0]
            or "application/octet-stream"
        )
    )

    db.add(row)
    db.commit()
    db.refresh(row)

    try:
        raw, engine_name = extract_text(path)

        row.raw_ocr_text = raw
        row.ocr_engine = engine_name
        if engine_name == "ocr_error" or "ocr_error" in engine_name.split("+"):
            raise RuntimeError(
                "OCR could not extract text. Please review the uploaded document or try another file."
            )

        extracted, model = extract_invoice(raw)

        row.llm_model = model
        row.extracted_json = json.dumps(extracted)

        for field in (
            "vendor_name",
            "invoice_number",
            "invoice_date",
            "due_date",
            "currency",
            "gstin",
            "subtotal",
            "cgst",
            "sgst",
            "igst",
            "total_tax",
            "total_amount"
        ):
            if field in extracted:
                setattr(row, field, extracted[field])

        issues = validate_invoice(extracted)

        row.validation_json = json.dumps(issues)

        row.processing_status = (
            "needs_review"
            if issues or not extracted
            else "ready_for_review"
        )

    except Exception as exc:
        # Record exception details in structured application logs.
        # Do not log invoice contents, OCR text or API credentials.
        logger.exception(
            "Invoice processing failed for invoice_id=%s",
            row.id
        )

        row.processing_status = "processing_error"

        row.validation_json = json.dumps([
            {
                "field": "processing",
                "severity": "error",
                "message": str(exc)
            }
        ])

    row.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(row)

    return serialize(row)


@app.get("/api/invoices")
def list_invoices(
    q: str = "",
    status: str = "",
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    query = db.query(Invoice)

    if q:
        like = f"%{q}%"

        query = query.filter(
            (Invoice.vendor_name.ilike(like))
            | (Invoice.invoice_number.ilike(like))
            | (Invoice.original_filename.ilike(like))
        )

    if status:
        query = query.filter(
            Invoice.processing_status == status
        )

    total = query.count()

    rows = (
        query.order_by(desc(Invoice.created_at))
        .offset(max(offset, 0))
        .limit(min(max(limit, 1), 200))
        .all()
    )

    return {
        "items": [serialize(r) for r in rows],
        "total": total
    }


@app.get("/api/invoices/{invoice_id}")
def get_invoice(
    invoice_id: str,
    db: Session = Depends(get_db)
):
    row = db.get(Invoice, invoice_id)

    if not row:
        raise HTTPException(404, "Invoice not found.")

    return serialize(row)


@app.get("/api/invoices/{invoice_id}/file")
def get_invoice_file(
    invoice_id: str,
    db: Session = Depends(get_db)
):
    from fastapi.responses import FileResponse

    row = db.get(Invoice, invoice_id)

    if not row:
        raise HTTPException(404, "Invoice not found.")

    path = settings.upload_dir / row.stored_filename

    if not path.exists():
        raise HTTPException(404, "Stored document is missing.")

    return FileResponse(
        path,
        filename=row.original_filename,
        media_type=row.mime_type
    )


@app.patch("/api/invoices/{invoice_id}")
def update_invoice(
    invoice_id: str,
    patch: InvoicePatch,
    db: Session = Depends(get_db)
):
    row = db.get(Invoice, invoice_id)

    if not row:
        raise HTTPException(404, "Invoice not found.")

    for key, value in patch.model_dump(exclude_unset=True).items():
        setattr(row, key, value)

    extracted = json.loads(row.extracted_json or "{}")
    extracted.update(patch.model_dump(exclude_unset=True))

    row.extracted_json = json.dumps(extracted)
    row.processing_status = "needs_review"
    row.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(row)

    return serialize(row)


@app.post("/api/invoices/{invoice_id}/validate")
def validate(
    invoice_id: str,
    db: Session = Depends(get_db)
):
    row = db.get(Invoice, invoice_id)

    if not row:
        raise HTTPException(404, "Invoice not found.")

    data = json.loads(row.extracted_json or "{}")

    for field in (
        "vendor_name",
        "invoice_number",
        "invoice_date",
        "due_date",
        "currency",
        "gstin",
        "subtotal",
        "cgst",
        "sgst",
        "igst",
        "total_tax",
        "total_amount"
    ):
        data[field] = getattr(row, field)

    issues = validate_invoice(data)

    row.validation_json = json.dumps(issues)

    row.processing_status = (
        "validated"
        if not any(x["severity"] == "error" for x in issues)
        else "needs_review"
    )

    row.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(row)

    return serialize(row)


@app.post("/api/invoices/{invoice_id}/submit")
def submit(
    invoice_id: str,
    db: Session = Depends(get_db)
):
    row = db.get(Invoice, invoice_id)

    if not row:
        raise HTTPException(404, "Invoice not found.")

    if row.submission_status == "submitted":
        raise HTTPException(
            409,
            "Invoice has already been submitted."
        )

    issues = json.loads(row.validation_json or "[]")

    if (
        not row.vendor_name
        or not row.invoice_number
        or row.total_amount is None
    ):
        raise HTTPException(
            409,
            "Required invoice fields are missing. Review and validate first."
        )

    if any(x.get("severity") == "error" for x in issues):
        raise HTTPException(
            409,
            "Resolve validation errors before submission."
        )

    row.submission_status = "submitted"
    row.processing_status = "submitted"
    row.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(row)

    return {
        "message": "Submitted to simulated finance workflow.",
        "simulation": True,
        "invoice": serialize(row)
    }


@app.get("/api/analytics/summary")
def analytics(db: Session = Depends(get_db)):
    rows = db.query(Invoice).all()

    return {
        "total": len(rows),
        "needs_review": sum(
            r.processing_status in ("needs_review", "processing_error")
            for r in rows
        ),
        "ready": sum(
            r.processing_status == "ready_for_review"
            for r in rows
        ),
        "submitted": sum(
            r.submission_status == "submitted"
            for r in rows
        )
    }

