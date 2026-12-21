
"""PDF validation and text extraction utilities for ReproducibilityAI."""

from pathlib import Path
import re
import uuid

import fitz  # PyMuPDF


class PDFProcessingError(Exception):
    """Raised when an uploaded PDF cannot be processed safely."""


MAX_PDF_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB


def convert_to_bytes(pdf_input) -> bytes:
    """
    Convert different PDF input types into bytes.

    Supports:
    - bytes
    - bytearray
    - Streamlit UploadedFile
    - file-like objects
    """

    if isinstance(pdf_input, bytes):
        return pdf_input

    if isinstance(pdf_input, bytearray):
        return bytes(pdf_input)

    # Streamlit UploadedFile supports getvalue().
    if hasattr(pdf_input, "getvalue"):
        return pdf_input.getvalue()

    # Other file-like objects.
    if hasattr(pdf_input, "read"):
        if hasattr(pdf_input, "seek"):
            pdf_input.seek(0)

        content = pdf_input.read()

        if isinstance(content, bytes):
            return content

    raise PDFProcessingError(
        "Unsupported PDF input. Please provide PDF bytes or a file-like object."
    )


def extract_pdf_text(pdf_input: bytes) -> dict:
    """
    Validate a PDF and extract selectable text page by page.

    Returns document metadata, extracted text, page-level statistics,
    and a text/scanned-document classification.

    OCR is not included.
    """

    pdf_bytes = convert_to_bytes(pdf_input)

    if not pdf_bytes:
        raise PDFProcessingError("The uploaded file is empty.")

    if len(pdf_bytes) > MAX_PDF_SIZE_BYTES:
        raise PDFProcessingError(
            "The PDF is larger than the 25 MB upload limit."
        )

    if b"%PDF-" not in pdf_bytes[:1024]:
        raise PDFProcessingError(
            "The file does not appear to be a valid PDF. "
            "Please upload a genuine .pdf file."
        )

    try:
        document = fitz.open(
            stream=pdf_bytes,
            filetype="pdf",
        )

    except Exception as exc:
        raise PDFProcessingError(
            "PyMuPDF could not open this file. "
            "It may be damaged or not a valid PDF."
        ) from exc

    try:

        if document.needs_pass:
            raise PDFProcessingError(
                "This PDF is password-protected. "
                "Please upload an unlocked copy."
            )

        page_texts = []
        page_details = []

        for page_number, page in enumerate(document, start=1):

            text = page.get_text("text") or ""
            cleaned_text = text.strip()
            image_count = len(page.get_images(full=True))

            page_texts.append(cleaned_text)

            page_details.append({
                "page": page_number,
                "characters": len(cleaned_text),
                "images": image_count,
            })

        page_count = len(page_texts)

        if page_count == 0:
            raise PDFProcessingError(
                "The PDF contains no pages."
            )

        full_text = "\n\n".join(
            f"--- Page {index} ---\n{text}"
            for index, text in enumerate(page_texts, start=1)
            if text
        )

        total_characters = sum(
            len(text) for text in page_texts
        )

        pages_with_text = sum(
            bool(text) for text in page_texts
        )

        pages_with_images = sum(
            detail["images"] > 0
            for detail in page_details
        )

        if total_characters == 0 and pages_with_images > 0:

            document_type = "likely_scanned"

            message = (
                "This PDF appears to contain scanned/image-based pages. "
                "No selectable text was found. "
                "OCR is not included in Stage 2."
            )

        elif total_characters == 0:

            document_type = "no_extractable_text"

            message = (
                "The PDF opened successfully, but no selectable text "
                "was found. The pages may be blank or contain text "
                "stored as graphics."
            )

        elif pages_with_text < page_count:

            document_type = "mixed"

            message = (
                "Text was extracted from some pages, but one or more "
                "pages have little or no selectable text. "
                "Those pages may be scanned."
            )

        elif total_characters < max(30, page_count * 20):

            document_type = "low_text"

            message = (
                "Only a small amount of text was extracted. "
                "Check whether this paper contains scanned pages "
                "or figures with embedded text."
            )

        else:

            document_type = "text_based"

            message = (
                "Selectable text was extracted successfully from the PDF."
            )

        metadata = document.metadata or {}

        return {
            "title": metadata.get("title")
            or "Not provided in PDF metadata",

            "author": metadata.get("author")
            or "Not provided in PDF metadata",

            "page_count": page_count,
            "total_characters": total_characters,
            "pages_with_text": pages_with_text,
            "pages_with_images": pages_with_images,
            "document_type": document_type,
            "message": message,
            "text": full_text,
            "page_details": page_details,
        }

    finally:
        document.close()


def save_uploaded_pdf(
    pdf_input,
    original_name: str,
    upload_dir: str = "uploads",
) -> str:
    """
    Save a PDF using a safe, unique filename.

    Accepts bytes or a Streamlit UploadedFile.
    Returns the saved file path.
    """

    pdf_bytes = convert_to_bytes(pdf_input)

    if not pdf_bytes:
        raise PDFProcessingError(
            "The uploaded PDF is empty."
        )

    if len(pdf_bytes) > MAX_PDF_SIZE_BYTES:
        raise PDFProcessingError(
            "The PDF is larger than the 25 MB upload limit."
        )

    if b"%PDF-" not in pdf_bytes[:1024]:
        raise PDFProcessingError(
            "The uploaded file does not appear to be a valid PDF."
        )

    directory = Path(upload_dir)
    directory.mkdir(parents=True, exist_ok=True)

    safe_name = Path(
        original_name or "research_paper.pdf"
    ).name

    safe_name = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        safe_name,
    ).strip("._")

    if not safe_name.lower().endswith(".pdf"):
        safe_name = f"{safe_name or 'research_paper'}.pdf"

    unique_name = (
        f"{uuid.uuid4().hex[:10]}_{safe_name}"
    )

    destination = directory / unique_name

    try:
        destination.write_bytes(pdf_bytes)

    except OSError as exc:
        raise PDFProcessingError(
            f"Could not save the uploaded PDF: {exc}"
        ) from exc

    return str(destination)
