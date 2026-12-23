
from src.ai.llm import llm
from src.ai.state import InterviewState


def generate_next_question(state: InterviewState):

    candidate = state["candidate"]
    target_job = state["target_job"]
    interview = state["interview"]

    conversation_history = state["conversation_history"]
    question_number = state["question_number"]

    prompt = f"""
    You are a professional  interviewer.

    Generate the next main interview question.

    Candidate Profile:
    {candidate}

    Target Job:
    {target_job}



    Experience Level:
    {interview.get("experience_level")}

    Previous Conversation:
    {conversation_history}

    Current Question Number:
    {question_number + 1}

    Instructions:
    - Generate exactly ONE new interview question.
    - Make it relevant to the target job.
    - Consider the candidate's profile and skills.
    - Adjust the question according to the candidate's experience level.
    - Generate a technical or behavioral question based on the target job requirements.
    - Avoid repeating previous questions.
    - Return only the question.
    """

    response = llm.invoke(prompt)

    next_question = response.content.strip()

    return {
        "current_question": next_question,
        "question_number": question_number + 1,
        "follow_up_count": 0,
        "current_answer": None,
        "current_evaluation": None,
        "conversation_history": state["conversation_history"] + [
            {
                "sender": "assistant",
                "message": next_question
            }
        ]
    }
