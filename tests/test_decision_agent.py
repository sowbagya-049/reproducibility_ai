from agent.decision_agent import decide_next_action

def test_agent_returns_action_for_missing_information():
    analysis = {
        "missing_information": [{"field": "Dataset"}],
        "ambiguous_information": [],
        "potential_contradictions": [],
        "summary": {"missing_count": 1, "ambiguous_count": 0, "available_count": 5, "total_required_fields": 6},
    }
    result = decide_next_action(analysis)
    assert isinstance(result, dict)
    assert result.get("recommended_action") or result.get("action_title")
    assert result.get("requires_human_review") is True

def test_agent_flags_contradictions():
    analysis = {
        "missing_information": [],
        "ambiguous_information": [],
        "potential_contradictions": [{"field": "preprocessing", "warning": "conflict"}],
        "summary": {"missing_count": 0, "ambiguous_count": 0, "available_count": 6, "total_required_fields": 6},
    }
    result = decide_next_action(analysis)
    assert "conflict" in str(result).lower()
