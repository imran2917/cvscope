from src.ai.llm import llm
from src.ai.state import InterviewState


def generate_first_question(state: InterviewState):

    candidate = state["candidate"]
    target_job = state["target_job"]
    
    prompt = f"""
    You are a friendly and professional human interviewer.

    Your task is to generate the first introduction question.

    CANDIDATE PROFILE:

    CV:
    {candidate.get("cv_text")}

    Skills:
    {candidate.get("skills")}

    Professional Description:
    {candidate.get("professional_description")}

    TARGET JOB:

    Role:
    {target_job.get("role_title")}

    INSTRUCTIONS:

    1. Generate exactly ONE introduction question.
    2. Ask the candidate to introduce themselves.
    3. Make the question natural, friendly and conversational.
    4. Consider the candidate's background.
    5. Do not ask technical questions.
    6. Do not ask multiple questions.
    7. Return only the question.
    """

    response = llm.invoke(prompt)

    question = response.content.strip()

    return {
        "current_question": question,
        "interview_phase" : "intro",
        "intro_question_number" : 1,
        "question_number": 0,
        "evaluation_history": [],
        "communication_evaluation_history": [],
        "conversation_history": state["conversation_history"] + [
            {
                "sender": "assistant",
                "message": question
            }
        ]
    }
