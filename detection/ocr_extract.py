"""
OCR extraction: pulls raw text out of an uploaded certificate so the
text-verification module has something to work with.

Images  -> pytesseract (requires the Tesseract-OCR binary installed on the
           system, NOT just the pip package — see README for install steps).
PDFs    -> tries embedded text first (PyPDF2); if the PDF is a scanned
           image with no embedded text, falls back to rendering the first
           page and running OCR on it (pdf2image + pytesseract).
"""

import io
from PIL import Image

import os
import shutil

try:
    import pytesseract

    # Locate the Tesseract binary: TESSERACT_CMD env var -> PATH -> default Windows install.
    _win_default = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    _cmd = os.environ.get("TESSERACT_CMD") or shutil.which("tesseract")
    if not _cmd and os.path.exists(_win_default):
        _cmd = _win_default
    if _cmd:
        pytesseract.pytesseract.tesseract_cmd = _cmd
except ImportError:
    pytesseract = None


def extract_text(file_path, ext):
    if ext == "pdf":
        return _extract_from_pdf(file_path)
    return _extract_from_image(file_path)


def _extract_from_image(file_path):
    if pytesseract is None:
        return {"text": "", "error": "pytesseract not installed"}

    img = Image.open(file_path)
    # Convert to RGB to avoid mode issues with palette/CMYK images
    if img.mode != "RGB":
        img = img.convert("RGB")

    text = pytesseract.image_to_string(img)
    return {"text": text.strip(), "source": "image_ocr"}


def _extract_from_pdf(file_path):
    text = ""
    try:
        import PyPDF2
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text() or ""
                text += page_text + "\n"
    except Exception:
        text = ""

    if text.strip():
        return {"text": text.strip(), "source": "pdf_embedded_text"}

    # Fallback: render first page as image and OCR it
    if pytesseract is None:
        return {"text": "", "error": "No embedded text and pytesseract not installed"}

    try:
        from pdf2image import convert_from_path
        pages = convert_from_path(file_path, first_page=1, last_page=1)
        if pages:
            buf = io.BytesIO()
            pages[0].save(buf, format="PNG")
            buf.seek(0)
            img = Image.open(buf)
            ocr_text = pytesseract.image_to_string(img)
            return {"text": ocr_text.strip(), "source": "pdf_rendered_ocr"}
    except Exception as e:
        return {"text": "", "error": f"PDF OCR fallback failed: {e}"}

    return {"text": "", "error": "Could not extract any text from PDF"}
