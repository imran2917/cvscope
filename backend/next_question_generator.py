
from src.ai.llm import llm
from src.ai.state import InterviewState


def generate_next_question(state: InterviewState):

    candidate = state["candidate"]

    target_job = state["target_job"]

    interview = state["interview"]

    conversation_history = state["conversation_history"]

    question_number = state["question_number"]

    prompt = f"""
    You are a professional AI interviewer.

    Generate the next main interview question.

    Candidate Profile:
    {candidate}

    Target Job:
    {target_job}

    Interview Type:
    {interview["interview_type"]}

    Difficulty:
    {interview["difficulty"]}

    Current Question Number:
    {question_number + 1}

    Total Questions:
    {interview["question_count"]}

    Previous Conversation:
    {conversation_history}

    Instructions:
    - Generate exactly one new interview question.
    - Make the question relevant to the target job.
    - Consider the candidate's skills and experience.
    - Follow the selected interview type.
    - Follow the selected difficulty.
    - Avoid repeating previous questions.
    - Gradually maintain appropriate interview difficulty.
    - Do not include explanations or answers.
    - Return only the interview question.
    """

    response = llm.invoke(prompt)

    next_question = response.content.strip()

    return {
        "current_question": next_question,
        "question_number": question_number + 1,
        "follow_up_count": 0,
        "current_answer": None,
        "current_evaluation": None
    }
