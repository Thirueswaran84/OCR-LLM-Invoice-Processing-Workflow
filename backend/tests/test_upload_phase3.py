import os
from pathlib import Path

# Configure the isolated Phase 3 environment before importing the application.
BACKEND_DIR = Path(__file__).resolve().parents[1]
PHASE3_DATA_DIR = BACKEND_DIR / "phase3_test_data"

os.environ["DATABASE_URL"] = (
    f"sqlite:///{(PHASE3_DATA_DIR / 'invoices_phase3_test.db').as_posix()}"
)
os.environ["DATA_DIR"] = str(PHASE3_DATA_DIR)
os.environ["UPLOAD_DIR"] = str(PHASE3_DATA_DIR / "uploads")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.main as main_module
from app.database import Base, get_db


@pytest.fixture
def isolated_client(tmp_path, monkeypatch):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    main_module.app.dependency_overrides[get_db] = override_get_db

    monkeypatch.setattr(main_module.settings, "upload_dir", upload_dir)
    monkeypatch.setattr(
        main_module,
        "extract_text",
        lambda path: ("Mock OCR text", "mock_ocr"),
    )
    monkeypatch.setattr(
        main_module,
        "extract_invoice",
        lambda text: ({}, None),
    )

    try:
        with TestClient(main_module.app) as client:
            yield client, upload_dir
    finally:
        main_module.app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.mark.parametrize(
    "filename,content,content_type",
    [
        (
            "invoice.pdf",
            b"%PDF-1.7\nPhase 3 test document",
            "application/pdf",
        ),
        (
            "invoice.png",
            b"\x89PNG\r\n\x1a\nPhase 3 test image",
            "image/png",
        ),
        (
            "invoice.jpg",
            b"\xff\xd8\xff\xe0Phase 3 test image",
            "image/jpeg",
        ),
        (
            "invoice.jpeg",
            b"\xff\xd8\xff\xe0Phase 3 test image",
            "image/jpeg",
        ),
    ],
)
def test_supported_file_uploads(
    isolated_client,
    filename,
    content,
    content_type,
):
    client, upload_dir = isolated_client

    response = client.post(
        "/api/invoices",
        files={
            "file": (filename, content, content_type)
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"]
    assert body["original_filename"] == filename
    assert body["stored_filename"]
    assert body["raw_ocr_text"] == "Mock OCR text"
    assert body["ocr_engine"] == "mock_ocr"

    stored_file = upload_dir / body["stored_filename"]
    assert stored_file.exists()
    assert stored_file.read_bytes() == content


def test_empty_file_returns_400(isolated_client):
    client, upload_dir = isolated_client

    response = client.post(
        "/api/invoices",
        files={"file": ("empty.png", b"", "image/png")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is empty."
    assert list(upload_dir.iterdir()) == []


def test_unsupported_extension_returns_415(isolated_client):
    client, upload_dir = isolated_client

    response = client.post(
        "/api/invoices",
        files={"file": ("invoice.txt", b"sample text", "text/plain")},
    )

    assert response.status_code == 415
    assert list(upload_dir.iterdir()) == []


def test_file_signature_mismatch_returns_415(isolated_client):
    client, upload_dir = isolated_client

    response = client.post(
        "/api/invoices",
        files={"file": ("invoice.png", b"not a PNG file", "image/png")},
    )

    assert response.status_code == 415
    assert response.json()["detail"] == (
        "File content does not match its extension."
    )
    assert list(upload_dir.iterdir()) == []

def test_upload_at_exact_size_limit(isolated_client):
    client, upload_dir = isolated_client

    limit = main_module.settings.max_upload_mb * 1024 * 1024
    content = b"\x89PNG\r\n\x1a\n" + b"x" * (limit - 8)

    response = client.post(
        "/api/invoices",
        files={"file": ("limit.png", content, "image/png")},
    )

    assert response.status_code == 200

    body = response.json()
    stored_file = upload_dir / body["stored_filename"]

    assert stored_file.exists()
    assert stored_file.stat().st_size == limit


def test_upload_exceeding_size_limit_returns_413(isolated_client):
    client, upload_dir = isolated_client

    limit = main_module.settings.max_upload_mb * 1024 * 1024
    content = b"\x89PNG\r\n\x1a\n" + b"x" * (limit - 7)

    response = client.post(
        "/api/invoices",
        files={"file": ("oversized.png", content, "image/png")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == (
        f"File exceeds {main_module.settings.max_upload_mb} MB limit."
    )
    assert list(upload_dir.iterdir()) == []


@pytest.mark.parametrize(
    "filename,content",
    [
        ("mismatch.pdf", b"\x89PNG\r\n\x1a\nFake PNG content"),
        ("mismatch.png", b"\xff\xd8\xff\xe0Fake JPEG content"),
        ("mismatch.jpeg", b"%PDF-1.7\nFake PDF content"),
    ],
)
def test_cross_format_signature_mismatch_returns_415(
    isolated_client,
    filename,
    content,
):
    client, upload_dir = isolated_client

    response = client.post(
        "/api/invoices",
        files={"file": (filename, content, "application/octet-stream")},
    )

    assert response.status_code == 415
    assert response.json()["detail"] == (
        "File content does not match its extension."
    )
    assert list(upload_dir.iterdir()) == []


def test_duplicate_original_filenames_get_unique_stored_names(isolated_client):
    client, upload_dir = isolated_client
    content = b"\x89PNG\r\n\x1a\nUnique filename test image"

    first_response = client.post(
        "/api/invoices",
        files={"file": ("invoice.png", content, "image/png")},
    )

    second_response = client.post(
        "/api/invoices",
        files={"file": ("invoice.png", content, "image/png")},
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_body = first_response.json()
    second_body = second_response.json()

    assert first_body["original_filename"] == "invoice.png"
    assert second_body["original_filename"] == "invoice.png"
    assert first_body["stored_filename"] != second_body["stored_filename"]

    first_file = upload_dir / first_body["stored_filename"]
    second_file = upload_dir / second_body["stored_filename"]

    assert first_file.exists()
    assert second_file.exists()
    assert first_file.read_bytes() == content
    assert second_file.read_bytes() == content


def test_path_like_filename_cannot_escape_upload_directory(isolated_client):
    client, upload_dir = isolated_client
    content = b"\x89PNG\r\n\x1a\nPath traversal test image"

    response = client.post(
        "/api/invoices",
        files={"file": ("..\\..\\invoice.png", content, "image/png")},
    )

    assert response.status_code == 200

    body = response.json()
    stored_file = (upload_dir / body["stored_filename"]).resolve()

    assert body["original_filename"] == "invoice.png"
    assert stored_file.parent == upload_dir.resolve()
    assert stored_file.exists()
    assert stored_file.read_bytes() == content


def test_ocr_failure_is_recorded_without_failing_upload(isolated_client, monkeypatch):
    client, upload_dir = isolated_client

    def failing_ocr(path):
        raise RuntimeError("Simulated OCR failure")

    monkeypatch.setattr(main_module, "extract_text", failing_ocr)

    response = client.post(
        "/api/invoices",
        files={
            "file": (
                "ocr_failure.png",
                b"\x89PNG\r\n\x1a\nOCR failure test image",
                "image/png",
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"]
    assert body["processing_status"] == "processing_error"
    assert body["validation"][0]["field"] == "processing"
    assert body["validation"][0]["severity"] == "error"
    assert body["validation"][0]["message"] == "Simulated OCR failure"

    stored_file = upload_dir / body["stored_filename"]
    assert stored_file.exists()


def test_extraction_failure_is_recorded_without_failing_upload(
    isolated_client,
    monkeypatch,
):
    client, upload_dir = isolated_client

    def failing_extraction(text):
        raise RuntimeError("Simulated extraction failure")

    monkeypatch.setattr(main_module, "extract_invoice", failing_extraction)

    response = client.post(
        "/api/invoices",
        files={
            "file": (
                "extraction_failure.png",
                b"\x89PNG\r\n\x1a\nExtraction failure test image",
                "image/png",
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"]
    assert body["processing_status"] == "processing_error"
    assert body["raw_ocr_text"] == "Mock OCR text"
    assert body["validation"][0]["field"] == "processing"
    assert body["validation"][0]["severity"] == "error"
    assert body["validation"][0]["message"] == (
        "Simulated extraction failure"
    )

    stored_file = upload_dir / body["stored_filename"]
    assert stored_file.exists()
