import pytest
from tools.gemini_extractor import extract_research_details, GeminiExtractionError

def test_empty_text_rejected():
    with pytest.raises(GeminiExtractionError, match="No extracted PDF text"):
        extract_research_details("")

def test_missing_api_key_rejected(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(GeminiExtractionError, match="GEMINI_API_KEY"):
        extract_research_details("A research paper text.")
