import io
import zipfile
import pytest
from tools.reproduction_generator import (
    validate_stage6_approval, build_reproduction_plan,
    generate_starter_project, ReproductionGenerationError
)

def approved_record():
    fields = ["paper_title", "research_objective", "research_problem", "dataset",
              "preprocessing", "model_architecture", "algorithms", "hyperparameters",
              "training_setup", "evaluation_metrics", "reported_results", "limitations"]
    items = []
    for field in fields:
        items.append({
            "field": field, "label": field.replace("_", " ").title(),
            "original_value": "Known value", "reviewed_value": "Known value",
            "original_status": "available", "review_status": "Accepted",
            "information_source": "Paper extraction", "evidence": []
        })
    return {"overall_decision": "Approved", "review_items": items}

def test_stage7_requires_approval():
    with pytest.raises(ReproductionGenerationError):
        validate_stage6_approval({"overall_decision": "Rejected", "review_items": [{"review_status": "Accepted"}]})

def test_plan_and_starter_zip_created():
    plan = build_reproduction_plan(approved_record(), "paper.pdf")
    assert plan["paper_title"] == "Known value"
    assert plan["assumptions"] == []
    result = generate_starter_project(plan)
    assert result["zip_bytes"]
    with zipfile.ZipFile(io.BytesIO(result["zip_bytes"])) as archive:
        names = archive.namelist()
        assert any(name.endswith("reproduction_plan.json") for name in names)
        assert any(name.endswith("train.py") for name in names)
