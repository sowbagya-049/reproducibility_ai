
from agent.decision_agent import decide_next_action


# Test Case 1: Missing information
test_analysis = {
    "missing_information": [
        {"field": "Dataset", "value": "Not specified"},
        {"field": "Hyperparameters", "value": "Not specified"}
    ],
    "ambiguous_information": [],
    "potential_contradictions": [],
    "summary": {
        "available": 9,
        "missing": 2,
        "ambiguous": 0,
        "total_required_fields": 11
    }
}

result = decide_next_action(test_analysis)

print("=" * 55)
print("       REPRODUCIBILITY AI - DECISION AGENT")
print("=" * 55)

print("\nAgent Status:", result["agent_status"])
print("Recommended Action:", result["recommended_action"])
print("Action:", result["action_title"])
print("\nReason:", result["reason"])

print("\nClarification Questions:")
for question in result["clarification_questions"]:
    print("-", question)

print("\nNext Step:", result["next_step"])
print("\nHuman Review Required:", result["requires_human_review"])
