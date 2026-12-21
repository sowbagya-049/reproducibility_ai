
from typing import Any


def decide_next_action(analysis: dict) -> dict:
    """
    Rule-based decision agent.

    Reads Stage 4 methodology analysis and recommends
    the next action. It does not approve research details.
    """

    missing = analysis.get("missing_information", [])
    ambiguous = analysis.get("ambiguous_information", [])
    contradictions = analysis.get("potential_contradictions", [])

    summary = analysis.get("summary", {})

    # Support both Stage 4 and Stage 5 summary key names.
    missing_count = summary.get(
        "missing_count",
        summary.get("missing", len(missing))
    )

    ambiguous_count = summary.get(
        "ambiguous_count",
        summary.get("ambiguous", len(ambiguous))
    )

    available_count = summary.get(
        "available_count",
        summary.get("available", 0)
    )

    required_count = summary.get(
        "total_required_fields",
        11
    )

    issues = []

    if missing_count > 0:
        issues.append("Some required research information is missing.")

    if ambiguous_count > 0:
        issues.append("Some extracted information is ambiguous.")

    if contradictions:
        issues.append("Potential contradictions were detected.")

    # Priority 1: Potential contradictions.
    if contradictions:
        return {
            "agent_status": "Action required",
            "recommended_action": "flag_conflicts",
            "action_title": "Review Potential Contradictions",
            "reason": (
                "The methodology analysis identified possible "
                "contradictions. Check these against the original paper."
            ),
            "issues": issues,
            "clarification_questions": [],
            "requires_human_review": True,
            "next_step": (
                "Review the flagged information and determine "
                "whether the contradictions are genuine."
            )
        }

    # Priority 2: A large amount of information is missing.
    if required_count > 0 and missing_count >= (
        required_count // 2 + 1
    ):
        return {
            "agent_status": "Action required",
            "recommended_action": "request_additional_document",
            "action_title": "Request Additional Research Information",
            "reason": (
                "A large amount of required methodology information "
                "is missing. Supporting documents or researcher input "
                "may be necessary."
            ),
            "issues": issues,
            "clarification_questions": [
                "Is there a supplementary document containing "
                "the missing experimental details?",
                "Can you provide the original dataset or its source?",
                "Is there another paper describing the implementation?"
            ],
            "requires_human_review": True,
            "next_step": (
                "Request supporting documents or additional "
                "information from the researcher."
            )
        }

    # Priority 3: Ambiguous information.
    if ambiguous:
        questions = []

        for item in ambiguous:
            if isinstance(item, dict):
                field = item.get(
                    "field",
                    item.get("description", "Research detail")
                )
                value = item.get("value", "")
            else:
                field = str(item)
                value = ""

            question = (
                f"Could you clarify the '{field}' information?"
            )

            if value:
                question += f" Extracted information: {value}"

            questions.append(question)

        return {
            "agent_status": "Waiting for clarification",
            "recommended_action": "request_clarification",
            "action_title": "Ask Researcher for Clarification",
            "reason": (
                "Some research details could not be interpreted "
                "with sufficient confidence."
            ),
            "issues": issues,
            "clarification_questions": questions,
            "requires_human_review": True,
            "next_step": (
                "Wait for the researcher to clarify the "
                "ambiguous information."
            )
        }

    # Priority 4: A smaller amount of information is missing.
    if missing:
        questions = []

        for item in missing:
            if isinstance(item, dict):
                field = item.get(
                    "field",
                    item.get("description", "Research detail")
                )
            else:
                field = str(item)

            questions.append(
                f"The paper does not clearly specify '{field}'. "
                "Can you provide this information?"
            )

        return {
            "agent_status": "Waiting for researcher input",
            "recommended_action": "request_clarification",
            "action_title": "Collect Missing Information",
            "reason": (
                "Some required details are not available "
                "in the uploaded research paper."
            ),
            "issues": issues,
            "clarification_questions": questions,
            "requires_human_review": True,
            "next_step": (
                "Ask the researcher to provide the missing details."
            )
        }

    # Priority 5: No issues detected by the current analysis.
    return {
        "agent_status": "Ready for researcher review",
        "recommended_action": "prepare_reproduction_plan",
        "action_title": "Prepare Reproduction Plan",
        "reason": (
            "The required research information appears to be "
            "available, and no potential contradictions were "
            "detected by the current checks."
        ),
        "issues": [],
        "clarification_questions": [],
        "requires_human_review": True,
        "next_step": (
            "Send the extracted methodology for human review "
            "before preparing the reproduction plan."
        )
    }
