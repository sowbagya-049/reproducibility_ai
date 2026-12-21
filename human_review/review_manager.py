
from datetime import datetime
from typing import Any


# Gemini extraction field names and their display labels.
REVIEW_FIELDS = {
    "research_objective": "Research Objective",
    "research_problem": "Research Problem",
    "dataset": "Dataset",
    "preprocessing": "Data Preprocessing",
    "model_architecture": "Model Architecture",
    "algorithms": "Algorithms",
    "hyperparameters": "Hyperparameters",
    "training_setup": "Training Setup",
    "evaluation_metrics": "Evaluation Metrics",
    "reported_results": "Reported Results",
    "limitations": "Limitations",
}

VALID_REVIEW_STATUSES = {
    "Pending",
    "Accepted",
    "Edited",
    "Incorrect",
    "Needs clarification",
    "Missing - researcher input required",
}


def create_review_items(extracted_data: dict) -> list:
    """
    Convert Gemini extraction output into editable review items.

    Original extraction status and evidence are preserved.
    Researcher decisions are stored separately.
    """

    review_items = []

    # Include the paper title as a reviewable item.
    title = extracted_data.get("paper_title", "")

    review_items.append({
        "field": "paper_title",
        "label": "Paper Title",
        "original_value": title,
        "reviewed_value": title,
        "original_status": "available" if title else "missing",
        "evidence": [],
        "review_status": "Needs clarification" if not title else "Pending",
        "reviewer_comment": "",
        "information_source": "Paper extraction",
    })

    for field, label in REVIEW_FIELDS.items():
        extracted_field = extracted_data.get(field, {})

        if isinstance(extracted_field, dict):
            value = extracted_field.get("value", "")
            original_status = extracted_field.get("status", "missing")
            evidence = extracted_field.get("evidence", [])
        else:
            value = extracted_field
            original_status = "available" if value else "missing"
            evidence = []

        if value is None:
            value = ""

        if not isinstance(value, str):
            value = str(value)

        if not isinstance(evidence, list):
            evidence = [str(evidence)] if evidence else []

        review_items.append({
            "field": field,
            "label": label,
            "original_value": value,
            "reviewed_value": value,
            "original_status": original_status,
            "evidence": evidence,
            "review_status": "Pending",
            "reviewer_comment": "",
            "information_source": "Paper extraction",
        })

    return review_items


def update_review_item(
    review_items: list,
    field: str,
    reviewed_value: str,
    review_status: str,
    reviewer_comment: str = "",
) -> list:
    """
    Update one review item without changing its original extraction.

    Researcher-provided information is labelled separately.
    """

    if review_status not in VALID_REVIEW_STATUSES:
        raise ValueError("Invalid review status.")

    updated_items = []

    for item in review_items:
        updated_item = item.copy()

        if updated_item["field"] == field:
            original_value = updated_item.get("original_value", "")
            updated_item["reviewed_value"] = reviewed_value.strip()
            updated_item["review_status"] = review_status
            updated_item["reviewer_comment"] = reviewer_comment.strip()

            if (
                not original_value.strip()
                and reviewed_value.strip()
            ):
                updated_item["information_source"] = (
                    "Researcher-provided"
                )
            elif reviewed_value.strip() != original_value.strip():
                updated_item["information_source"] = (
                    "Researcher-edited"
                )
            else:
                updated_item["information_source"] = (
                    "Paper extraction"
                )

        updated_items.append(updated_item)

    return updated_items


def get_review_summary(review_items: list) -> dict:
    """Count the current researcher review decisions."""

    summary = {
        "total_fields": len(review_items),
        "pending": 0,
        "accepted": 0,
        "edited": 0,
        "incorrect": 0,
        "needs_clarification": 0,
        "researcher_input_required": 0,
    }

    status_mapping = {
        "Pending": "pending",
        "Accepted": "accepted",
        "Edited": "edited",
        "Incorrect": "incorrect",
        "Needs clarification": "needs_clarification",
        "Missing - researcher input required": (
            "researcher_input_required"
        ),
    }

    for item in review_items:
        status = item.get("review_status", "Pending")
        key = status_mapping.get(status, "pending")
        summary[key] += 1

    summary["reviewed"] = (
        summary["total_fields"] - summary["pending"]
    )

    return summary


def validate_review_for_approval(review_items: list) -> tuple:
    """
    Check whether the researcher has reviewed every field.

    Missing or incorrect information can still be recorded,
    but it must not silently become verified.
    """

    pending_fields = []
    unresolved_fields = []

    for item in review_items:
        status = item.get("review_status", "Pending")
        value = item.get("reviewed_value", "").strip()

        if status == "Pending":
            pending_fields.append(item["label"])

        if status in {
            "Needs clarification",
            "Incorrect",
            "Missing - researcher input required",
        }:
            unresolved_fields.append(item["label"])

        if status == "Edited" and not value:
            unresolved_fields.append(item["label"])

    if pending_fields:
        return (
            False,
            "Review every field before approving. Pending: "
            + ", ".join(pending_fields),
        )

    if unresolved_fields:
        return (
            False,
            "Some fields still need attention: "
            + ", ".join(unresolved_fields),
        )

    return True, "All fields have been reviewed."


def create_review_record(
    review_items: list,
    overall_decision: str,
    overall_comment: str = "",
) -> dict:
    """
    Create a record of the researcher's overall decision.
    """

    allowed_decisions = {
        "Approved",
        "Rejected",
        "More analysis requested",
    }

    if overall_decision not in allowed_decisions:
        raise ValueError("Invalid overall review decision.")

    can_approve, validation_message = (
        validate_review_for_approval(review_items)
    )

    if overall_decision == "Approved" and not can_approve:
        raise ValueError(validation_message)

    return {
        "review_items": review_items,
        "overall_decision": overall_decision,
        "overall_comment": overall_comment.strip(),
        "validation_message": validation_message,
        "reviewed_at": datetime.now().isoformat(
            timespec="seconds"
        ),
        "requires_human_review": False,
    }
