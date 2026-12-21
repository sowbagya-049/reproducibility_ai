from tools.methodology_analyzer import analyse_extracted_details, generate_reproduction_checklist

def test_missing_fields_are_reported():
    result = analyse_extracted_details({})
    assert isinstance(result, dict)
    assert result["missing_information"]
    assert result["summary"]["missing_count"] > 0

def test_available_and_ambiguous_fields_are_classified():
    data = {
        "paper_title": "Example paper",
        "dataset": {"value": "Dataset A", "status": "available", "evidence": ["Dataset A was used."]},
        "preprocessing": {"value": "Unclear preprocessing description", "status": "ambiguous", "evidence": []},
    }
    result = analyse_extracted_details(data)
    assert result["summary"]["available_count"] >= 1
    assert result["summary"]["ambiguous_count"] >= 1
    assert generate_reproduction_checklist(result)
