from src.ai.state import InterviewState


def decide_next_action(state: InterviewState):

    evaluation = state["current_evaluation"]
    score = evaluation["score"]

    question_number = state["question_number"]
    question_count = state["interview"]["question_count"]

    follow_up_count = state["follow_up_count"]

    if question_number >= question_count:
        next_action = "generate_report"

    elif score < 60 and follow_up_count < 1:
        next_action = "follow_up"

    else:
        next_action = "next_question"

    return {
        "next_action": next_action
    }