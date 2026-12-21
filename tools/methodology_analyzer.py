
"""
Stage 4: Methodology Analysis and Missing Information Detection

Reads the structured output from Stage 3 and identifies:
- Available research details
- Missing information
- Ambiguous information
- Potential contradictions
- Methodology summary
- Reproducibility readiness
"""

from typing import Any


REQUIRED_FIELDS = {
    "title": "Research paper title",
    "objective": "Research objective",
    "problem": "Problem being addressed",
    "dataset": "Dataset name, source, or description",
    "preprocessing": "Data preprocessing steps",
    "model_architecture": "Model architecture",
    "algorithms": "Algorithms used",
    "hyperparameters": "Hyperparameters",
    "training_setup": "Training setup",
    "evaluation_metrics": "Evaluation metrics",
    "results": "Experimental results",
}

FIELD_LABELS = {
    "title": "Title",
    "objective": "Objective",
    "problem": "Research problem",
    "dataset": "Dataset",
    "preprocessing": "Preprocessing",
    "model_architecture": "Model architecture",
    "algorithms": "Algorithms",
    "hyperparameters": "Hyperparameters",
    "training_setup": "Training setup",
    "evaluation_metrics": "Evaluation metrics",
    "results": "Results",
    "limitations": "Limitations",
}


def _normalise_field(field: Any) -> dict:
    """Convert an extracted field into a consistent structure."""

    if isinstance(field, dict):
        value = field.get("value", "")
        status = field.get("status", "")
        evidence = field.get("evidence", [])

        if isinstance(evidence, str):
            evidence = [evidence]

        return {
            "value": str(value or "").strip(),
            "status": str(status or "").lower().strip(),
            "evidence": evidence if isinstance(evidence, list) else [],
        }

    if field is None:
        return {"value": "", "status": "missing", "evidence": []}

    return {
        "value": str(field).strip(),
        "status": "available" if str(field).strip() else "missing",
        "evidence": [],
    }


def analyse_extracted_details(extracted_details: dict) -> dict:
    """
    Analyse Stage 3 extraction output.

    Expected format:
    {
        "dataset": {
            "value": "Dataset name",
            "status": "available",
            "evidence": ["Evidence from paper"]
        }
    }
    """

    if not isinstance(extracted_details, dict):
        raise ValueError("Extracted research details must be a dictionary.")

    normalised = {
        key: _normalise_field(value)
        for key, value in extracted_details.items()
    }

    missing = []
    ambiguous = []
    available = []

    for field, description in REQUIRED_FIELDS.items():
        item = normalised.get(field)

        if item is None:
            missing.append({
                "field": field,
                "description": description,
                "reason": "This field was not returned by the extraction stage.",
            })
            continue

        value = item["value"]
        status = item["status"]

        if status == "missing" or not value:
            missing.append({
                "field": field,
                "description": description,
                "reason": "The paper does not provide this information clearly.",
            })

        elif status == "ambiguous":
            ambiguous.append({
                "field": field,
                "description": description,
                "value": value,
                "reason": "The extracted information needs researcher clarification.",
            })

        else:
            available.append({
                "field": field,
                "description": description,
                "value": value,
                "evidence": item["evidence"],
            })

    methodology_steps = []

    methodology_fields = [
        ("dataset", "Dataset"),
        ("preprocessing", "Preprocessing"),
        ("model_architecture", "Model architecture"),
        ("algorithms", "Algorithms"),
        ("hyperparameters", "Hyperparameters"),
        ("training_setup", "Training"),
        ("evaluation_metrics", "Evaluation"),
        ("results", "Results"),
    ]

    for field, label in methodology_fields:
        item = normalised.get(field)

        if item and item["value"] and item["status"] != "missing":
            methodology_steps.append({
                "step": label,
                "description": item["value"],
                "status": item["status"],
            })

    contradictions = detect_potential_contradictions(normalised)

    missing_count = len(missing)
    ambiguous_count = len(ambiguous)

    if missing_count == 0 and ambiguous_count == 0:
        readiness = "Ready for researcher review"
    elif len(missing) <= 3 and ambiguous_count <= 2:
        readiness = "Partially Reproducible"
    else:
        readiness = "Insufficient Information"

    return {
        "methodology_steps": methodology_steps,
        "available_information": available,
        "missing_information": missing,
        "ambiguous_information": ambiguous,
        "potential_contradictions": contradictions,
        "reproducibility_status": readiness,
        "summary": {
            "total_required_fields": len(REQUIRED_FIELDS),
            "available_count": len(available),
            "missing_count": missing_count,
            "ambiguous_count": ambiguous_count,
            "potential_contradiction_count": len(contradictions),
        },
    }


def detect_potential_contradictions(details: dict) -> list:
    """
    Flag possible contradictions using simple text checks.

    These are warnings for human review, not proof that
    the paper contains an actual contradiction.
    """

    warnings = []

    # Check whether the same field contains conflicting statements.
    for field, item in details.items():
        value = item.get("value", "")

        if not isinstance(value, str) or not value:
            continue

        text = value.lower()

        conflict_pairs = [
            ("no preprocessing", "normalization"),
            ("without augmentation", "data augmentation"),
            ("not augmented", "augmentation was applied"),
            ("frozen layers", "all layers were trained"),
        ]

        for first, second in conflict_pairs:
            if first in text and second in text:
                warnings.append({
                    "field": field,
                    "warning": (
                        f"Possible conflicting statements detected: "
                        f"'{first}' and '{second}'."
                    ),
                    "severity": "Review required",
                })

    return warnings


def generate_reproduction_checklist(analysis: dict) -> list:
    """Create a checklist of items the researcher should verify."""

    checklist = []

    for item in analysis.get("missing_information", []):
        checklist.append({
            "item": item["description"],
            "status": "Missing",
            "action": "Check the paper, supplementary material, or contact the authors.",
        })

    for item in analysis.get("ambiguous_information", []):
        checklist.append({
            "item": item["description"],
            "status": "Needs clarification",
            "action": "Ask the researcher to verify the extracted information.",
        })

    for item in analysis.get("potential_contradictions", []):
        checklist.append({
            "item": item["field"],
            "status": "Potential contradiction",
            "action": "Review the original paper and resolve the conflict.",
        })

    return checklist
