import pytest
import fitz

@pytest.fixture
def sample_pdf_bytes():
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "A sample research paper with enough selectable text for testing.")
    data = doc.tobytes()
    doc.close()
    return data
