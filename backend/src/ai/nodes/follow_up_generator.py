
from src.ai.state import InterviewState
from src.ai.streaming import stream_llm_response

def generate_follow_up(state: InterviewState):

    question = state["current_question"]
    answer = state["current_answer"]
    evaluation = state["current_evaluation"]

    target_job = state["target_job"]
    candidate = state["candidate"]
    interview = state["interview"]

    conversation_history = state["conversation_history"]

    prompt = f"""
    You are an AI professional interviewer who conducts both technical and behavioral interviews.

    Generate one focused follow-up question.

    Original Question:
    {question}

    Candidate Answer:
    {answer}

    Answer Evaluation:
    {evaluation}

    Candidate Profile:
    {candidate}

    Target Job:
    {target_job}

    Experience Level:
    {interview.get("experience_level")}

    Previous Conversation:
    {conversation_history}

    Instructions:
    - Focus on weaknesses in the candidate's answer.
    - Ask for clarification or deeper explanation.
    - Keep the question relevant to the target job.
    - Consider the candidate's skills and experience.
    - Do not repeat the original question.
    - Generate only one question.
    - Do not include explanations or evaluation.
    """

    # Stream the follow-up question.
    follow_up_question = stream_llm_response(prompt)

    return {
        "current_question": follow_up_question,
        "follow_up_count": state["follow_up_count"] + 1
    }
