from src.ai.llm import llm
from src.ai.state import InterviewState


def generate_first_question(state: InterviewState):

    candidate = state["candidate"]
    target_job = state["target_job"]
    interview = state["interview"]

    prompt = f"""
    You are a professional  interviewer.

    Your task is to generate the first interview question.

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

    Seniority:
    {target_job.get("seniority_level")}

    Job Description:
    {target_job.get("role_description")}

    Required Skills:
    {target_job.get("required_skills")}

    Responsibilities:
    {target_job.get("responsibilities")}


    INTERVIEW SETTINGS:

   
    Experience:
    {interview.get("experience_level")}


    INSTRUCTIONS:

    1. Generate exactly ONE interview question.
    2. Personalize it using the candidate's profile.
    3. Make it relevant to the selected target job.
    4. Adjust the question according to the candidate's experience level.
    5. Generate a technical or behavioral question based on the target job requirements.
    6. Do not provide the answer.
    7. Do not generate multiple questions.
    8. Return only the interview question.
    """

    response = llm.invoke(prompt)

    question = response.content.strip()

    return {
        "current_question": question,
        "question_number": 1,
        "conversation_history": state["conversation_history"] + [
            {
                "sender": "assistant",
                "message": question
            }
        ]
    }
