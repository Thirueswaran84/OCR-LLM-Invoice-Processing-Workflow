import os
from pathlib import Path

# Keep this test module's application database isolated from original project data.
BACKEND_DIR = Path(__file__).resolve().parents[1]
PHASE5_DATA_DIR = BACKEND_DIR / "phase5_error_test_data"
PHASE5_DATA_DIR.mkdir(parents=True, exist_ok=True)

os.environ["DATABASE_URL"] = (
    f"sqlite:///{(PHASE5_DATA_DIR / 'invoices_phase5_error_test.db').as_posix()}"
)
os.environ["DATA_DIR"] = str(PHASE5_DATA_DIR)
os.environ["UPLOAD_DIR"] = str(PHASE5_DATA_DIR / "uploads")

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

    try:
        with TestClient(main_module.app) as client:
            yield client, upload_dir
    finally:
        main_module.app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


def test_ocr_diagnostic_result_is_recorded_without_llm_extraction(
    isolated_client,
    monkeypatch,
):
    client, upload_dir = isolated_client

    diagnostic_text = (
        "[OCR could not extract text: simulated Tesseract failure]"
    )
    extraction_called = False

    monkeypatch.setattr(
        main_module,
        "extract_text",
        lambda path: (diagnostic_text, "ocr_error"),
    )

    def unexpected_extraction(text):
        nonlocal extraction_called
        extraction_called = True
        raise AssertionError(
            "LLM extraction must not run when OCR returns ocr_error."
        )

    monkeypatch.setattr(
        main_module,
        "extract_invoice",
        unexpected_extraction,
    )

    response = client.post(
        "/api/invoices",
        files={
            "file": (
                "ocr_diagnostic_failure.png",
                b"\x89PNG\r\n\x1a\nPhase 5 OCR diagnostic test",
                "image/png",
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"]
    assert body["processing_status"] == "processing_error"
    assert body["raw_ocr_text"] == diagnostic_text
    assert body["ocr_engine"] == "ocr_error"

    assert body["validation"][0]["field"] == "processing"
    assert body["validation"][0]["severity"] == "error"
    assert body["validation"][0]["message"] == (
        "OCR could not extract text. Please review the uploaded document "
        "or try another file."
    )

    assert extraction_called is False

    stored_file = upload_dir / body["stored_filename"]
    assert stored_file.exists()