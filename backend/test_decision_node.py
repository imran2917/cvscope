from src.ai.nodes.decision_node import decide_next_action

test_state = {
    "current_evaluation": {
        "score": 90
    },

    "question_number": 5,
    "follow_up_count": 0,

    "interview": {
        "question_count": 5
    }
}

result = decide_next_action(test_state)

print("Decision:", result["next_action"])

result = decide_next_action(test_state)

print("Decision:", result["next_action"])



