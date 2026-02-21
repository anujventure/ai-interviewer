"""
slide_extractor.py — Extracts text from uploaded presentation files.

Supports:
  - .pptx  → Uses python-pptx to extract text directly (no OCR needed!)
  - .pdf   → Uses PyMuPDF (fitz) to extract text and render page images
  - .png / .jpg → Returns as base64 images for OpenAI Vision OCR
"""

import io
import base64
from PIL import Image


def extract_text_from_pptx(file_bytes: bytes) -> str:
    """
    Extract ALL text from every slide in a .pptx file.
    Returns a markdown-formatted string with slide headings.
    """
    try:
        from pptx import Presentation
    except ImportError:
        return "[ERROR] python-pptx is not installed. Run: pip install python-pptx"

    prs = Presentation(io.BytesIO(file_bytes))
    all_text = []

    for slide_num, slide in enumerate(prs.slides, start=1):
        slide_texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    text = paragraph.text.strip()
                    if text:
                        slide_texts.append(text)

            # Also extract text from tables
            if shape.has_table:
                table = shape.table
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        slide_texts.append(row_text)

        if slide_texts:
            all_text.append(f"### Slide {slide_num}\n" + "\n".join(f"- {t}" for t in slide_texts))

    return "\n\n".join(all_text) if all_text else "No text found in the presentation."


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Extract text from every page of a PDF file using PyMuPDF.
    Returns a markdown-formatted string with page headings.
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return "[ERROR] PyMuPDF is not installed. Run: pip install PyMuPDF"

    doc = fitz.open(stream=file_bytes, filetype="pdf")
    all_text = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text().strip()
        if text:
            all_text.append(f"### Page {page_num + 1}\n{text}")

    doc.close()
    return "\n\n".join(all_text) if all_text else "No text found in the PDF."


def pdf_pages_to_base64(file_bytes: bytes, max_pages: int = 6) -> list:
    """
    Render PDF pages as JPEG images and return as base64 strings.
    Useful when text extraction misses diagrams/charts.
    """
    try:
        import fitz
    except ImportError:
        return []

    doc = fitz.open(stream=file_bytes, filetype="pdf")
    images = []

    for page_num in range(min(len(doc), max_pages)):
        page = doc[page_num]
        pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))  # 1.5x zoom
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        img.thumbnail((800, 800))

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80)
        images.append(base64.b64encode(buf.getvalue()).decode("utf-8"))

    doc.close()
    return images


def image_to_base64(file_bytes: bytes) -> str:
    """Convert an uploaded image file to a base64 JPEG string."""
    img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
    img.thumbnail((800, 800))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode("utf-8")
