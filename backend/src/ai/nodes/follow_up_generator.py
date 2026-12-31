from src.ai.state import InterviewState
from src.ai.streaming import stream_llm_response


def generate_follow_up(state: InterviewState) -> dict:
    prompt = f"""
You are an AI professional interviewer who conducts both technical and behavioral interviews.
Generate one focused follow-up question.

Original Question: {state["current_question"]}
Candidate Answer: {state["current_answer"]}
Answer Evaluation: {state["current_evaluation"]}
Candidate Profile: {state["candidate"]}
Target Job: {state["target_job"]}
Experience Level: {state["interview"].get("experience_level")}
Previous Conversation: {state["conversation_history"]}

Instructions:
- Focus on weaknesses in the candidate's answer.
- Ask for clarification or deeper explanation.
- Keep the question relevant to the target job.
- Consider the candidate's skills and experience.
- Do not repeat the original question.
- Generate only one question.
- Do not include explanations or evaluation.
""".strip()

    follow_up_question = stream_llm_response(prompt)
    return {
        "current_question": follow_up_question,
        "follow_up_count": state["follow_up_count"] + 1,
    }
