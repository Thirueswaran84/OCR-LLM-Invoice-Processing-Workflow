# Architecture Notes

1. React SPA calls FastAPI through `/api` (Vite proxy in development).
2. FastAPI validates file extension, signature and size before storing under a UUID filename.
3. PyMuPDF reads text-native PDFs and rasterizes scanned pages. OpenCV/Pillow preprocess images.
4. Tesseract performs primary OCR. PaddleOCR is optional and must be enabled only after its compatible CPU runtime is installed and tested.
5. OCR text can be sent to OpenRouter when LLM integration is explicitly enabled. Only model IDs ending in `:free` are eligible for this project's fallback list.
6. Structured fields are persisted in SQLite. The UI allows a user to edit and save them.
7. Validation checks required fields, GSTIN shape and financial arithmetic using Decimal.
8. Submission is a local mock finance action; it is not a live ERP connector.

## Trust boundaries
- Uploaded files and OCR text are untrusted input.
- LLM output is untrusted and must be parsed, validated and reviewed.
- OpenRouter API keys stay in backend environment variables.
- The local database and uploads directory contain sensitive business data; use synthetic invoices while developing.
