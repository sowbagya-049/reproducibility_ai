import pytest
from human_review.review_manager import (
    create_review_items, update_review_item, validate_review_for_approval,
    create_review_record
)

def sample_extraction():
    return {
        "paper_title": "Example paper",
        "dataset": {"value": "Dataset A", "status": "available", "evidence": ["Evidence"]},
        "hyperparameters": {"value": "", "status": "missing", "evidence": []},
    }

def test_review_items_preserve_original_extraction():
    items = create_review_items(sample_extraction())
    dataset = next(x for x in items if x["field"] == "dataset")
    assert dataset["original_value"] == "Dataset A"
    assert dataset["review_status"] == "Pending"

def test_approval_blocked_while_pending():
    items = create_review_items(sample_extraction())
    valid, message = validate_review_for_approval(items)
    assert valid is False
    assert "Pending" in message

def test_edited_value_is_tracked_separately():
    items = create_review_items(sample_extraction())
    items = update_review_item(items, "dataset", "Corrected dataset", "Edited", "Verified by researcher")
    item = next(x for x in items if x["field"] == "dataset")
    assert item["original_value"] == "Dataset A"
    assert item["reviewed_value"] == "Corrected dataset"
    assert item["information_source"] == "Researcher-edited"

def test_approval_rejects_unresolved_missing():
    items = create_review_items(sample_extraction())
    for item in items:
        status = "Accepted" if item["field"] != "hyperparameters" else "Missing - researcher input required"
        items = update_review_item(items, item["field"], item["reviewed_value"], status)
    with pytest.raises(ValueError):
        create_review_record(items, "Approved")
