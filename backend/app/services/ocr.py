from pathlib import Path
import io
import math

import pymupdf
from PIL import Image
import cv2
import numpy as np
import pytesseract

from ..config import settings


# Document processing safeguards.
MAX_PDF_PAGES = 100
MAX_IMAGE_PIXELS = 20_000_000
PDF_RENDER_SCALE = 2.0


def _validate_dimensions(width: int, height: int) -> None:
    """Reject invalid or excessively large images."""
    if width <= 0 or height <= 0:
        raise ValueError("Invalid image dimensions")

    if width * height > MAX_IMAGE_PIXELS:
        raise ValueError(
            f"Image exceeds the processing limit of "
            f"{MAX_IMAGE_PIXELS:,} pixels"
        )



def _preprocess(pil_image: Image.Image) -> Image.Image:
    """Convert an image into a denoised, thresholded OCR image."""
    _validate_dimensions(*pil_image.size)

    with pil_image.convert("RGB") as rgb_image:
        image = cv2.cvtColor(
            np.array(rgb_image),
            cv2.COLOR_RGB2BGR
        )

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    gray = cv2.fastNlMeansDenoising(
        gray, None, 10, 7, 21
    )

    processed = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11
    )

    return Image.fromarray(processed)

def _pages(path: Path):
    """Yield document pages as native text or managed images."""

    if path.suffix.lower() == ".pdf":
        document = pymupdf.open(path)

        try:
            if document.page_count > MAX_PDF_PAGES:
                raise ValueError(
                    f"PDF exceeds the maximum limit of "
                    f"{MAX_PDF_PAGES} pages"
                )

            for page in document:
                text = page.get_text("text").strip()

                if text:
                    yield None, text
                    continue

                page_width = math.ceil(
                    page.rect.width * PDF_RENDER_SCALE
                )
                page_height = math.ceil(
                    page.rect.height * PDF_RENDER_SCALE
                )

                _validate_dimensions(
                    page_width,
                    page_height
                )

                pix = page.get_pixmap(
                    matrix=pymupdf.Matrix(
                        PDF_RENDER_SCALE,
                        PDF_RENDER_SCALE
                    ),
                    alpha=False
                )

                image_stream = io.BytesIO(
                    pix.tobytes("png")
                )

                try:
                    image = Image.open(image_stream)
                    image.load()
                finally:
                    image_stream.close()

                try:
                    yield image, ""
                finally:
                    image.close()

        finally:
            document.close()

    else:
        image = Image.open(path)

        try:
            _validate_dimensions(*image.size)
            image.load()
            yield image, ""

        finally:
            image.close()


def extract_text(path: Path) -> tuple[str, str]:
    """Extract text using native PDF text or configured OCR engines."""

    if (
        settings.tesseract_cmd
        and settings.tesseract_cmd != "tesseract"
    ):
        pytesseract.pytesseract.tesseract_cmd = (
            settings.tesseract_cmd
        )

    texts = []
    engines = []

    pages = _pages(path)

    try:
        for image, native_text in pages:

            if native_text:
                texts.append(native_text)
                engines.append("pymupdf_text")
                continue

            if image is None:
                continue

            with image:
                with _preprocess(image) as prepared:

                    try:
                        text = pytesseract.image_to_string(
                            prepared,
                            config="--oem 3 --psm 6"
                        )

                        if text.strip():
                            texts.append(text)
                            engines.append("tesseract")
                            continue

                    except Exception as exc:
                        tesseract_error = str(exc)

                    else:
                        tesseract_error = (
                            "Tesseract returned empty text"
                        )

                    texts.append(
                        f"[OCR could not extract text: "
                        f"{tesseract_error}]"
                    )
                    engines.append("ocr_error")

    finally:
        pages.close()

    return (
        "\n\n".join(texts).strip(),
        "+".join(dict.fromkeys(engines)) or "none"
    )
