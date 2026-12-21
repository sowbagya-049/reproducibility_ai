import pytest
from tools.pdf_processor import extract_pdf_text, save_uploaded_pdf, PDFProcessingError

def test_extract_valid_pdf(sample_pdf_bytes):
    result = extract_pdf_text(sample_pdf_bytes)
    assert isinstance(result, dict)
    assert result.get("page_count", result.get("total_pages", 1)) >= 1
    assert "sample research paper" in str(result).lower()

def test_empty_pdf_rejected():
    with pytest.raises(PDFProcessingError):
        extract_pdf_text(b"")

def test_non_pdf_rejected():
    with pytest.raises(PDFProcessingError):
        extract_pdf_text(b"this is not a pdf")

def test_corrupt_pdf_rejected():
    with pytest.raises(PDFProcessingError):
        extract_pdf_text(b"%PDF-1.7\\nnot a real pdf")

def test_save_pdf(tmp_path, sample_pdf_bytes):
    path = save_uploaded_pdf(sample_pdf_bytes, "sample.pdf", str(tmp_path))
    assert path
    assert __import__("pathlib").Path(path).exists()
