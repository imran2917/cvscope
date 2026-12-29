from langgraph.types import interrupt

from src.ai.state import InterviewState


def wait_for_answer(state: InterviewState):

    answer = interrupt("Please submit your answer.")

    return {
        "current_answer": answer,
        "conversation_history": state["conversation_history"] + [
            {
                "sender": "user",
                "message": answer
            }
        ]
    }   