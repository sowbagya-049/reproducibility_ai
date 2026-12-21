from tools.methodology_analyzer import analyse_extracted_details
from agent.decision_agent import decide_next_action
from human_review.review_manager import create_review_items, update_review_item, create_review_record
from tools.reproduction_generator import build_reproduction_plan

def test_extraction_analysis_to_review_and_plan():
    # Gemini is deliberately not called; this test uses a fixed extraction fixture.
    extracted = {
        "paper_title": "Reproducibility Test Paper",
        "research_objective": {"value": "Test an example method", "status": "available", "evidence": ["Objective statement"]},
        "dataset": {"value": "Dataset A", "status": "available", "evidence": ["Dataset A"]},
        "preprocessing": {"value": "Not specified", "status": "missing", "evidence": []},
        "model_architecture": {"value": "Model A", "status": "available", "evidence": ["Model A"]},
    }
    analysis = analyse_extracted_details(extracted)
    decision = decide_next_action(analysis)
    assert decision["requires_human_review"] is True

    items = create_review_items(extracted)
    # Mark all fields as reviewed. Keep genuinely missing fields explicitly labelled.
    for item in list(items):
        if item["original_status"] == "missing" or not item["reviewed_value"]:
            status = "Missing - researcher input required"
            value = item["reviewed_value"]
        else:
            status = "Accepted"
            value = item["reviewed_value"]
        items = update_review_item(items, item["field"], value, status)

    record = create_review_record(items, "More analysis requested")
    assert record["overall_decision"] == "More analysis requested"
    # Stage 7 correctly refuses a non-approved Stage 6 record.
    from tools.reproduction_generator import ReproductionGenerationError
    import pytest
    with pytest.raises(ReproductionGenerationError):
        build_reproduction_plan(record)
