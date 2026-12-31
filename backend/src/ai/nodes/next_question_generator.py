
from src.ai.state import InterviewState
from src.ai.streaming import stream_llm_response


def generate_next_question(state: InterviewState):

    candidate = state["candidate"]
    target_job = state["target_job"]
    interview = state["interview"]

    conversation_history = state["conversation_history"]
    question_number = state["question_number"]
    intro_question_number = state["intro_question_number"]
    interview_phase = state["interview_phase"]

    # Generate the next introduction question.
    if interview_phase == "intro" and intro_question_number < 3:

        next_intro_number = intro_question_number + 1
        next_main_number = 0
        next_phase = "intro"

        prompt = f"""
        You are a friendly and professional human interviewer.

        Generate introduction question number {next_intro_number}.

        Candidate Profile:
        {candidate}

        Target Job:
        {target_job}

        Previous Conversation:
        {conversation_history}

        Instructions:
        - Ask about the candidate's background, education,
          interests, projects or professional journey.
        - Make the question natural and conversational.
        - Consider what the candidate has already shared.
        - Avoid repeating previous questions.
        - Do not ask technical questions.
        - Generate exactly ONE question.
        - Return only the question.
        """

    # Generate the next main interview question.
    else:

        next_intro_number = intro_question_number
        next_main_number = question_number + 1
        next_phase = "main"

        prompt = f"""
        You are a professional human interviewer.

        Generate main interview question number {next_main_number}.

        Candidate Profile:
        {candidate}

        Target Job:
        {target_job}

        Experience Level:
        {interview.get("experience_level")}

        Previous Conversation:
        {conversation_history}

        Instructions:
        - Generate a technical or behavioral question.
        - Make it relevant to the target job.
        - Consider the candidate's profile and skills.
        - Adjust difficulty according to experience level.
        - Avoid repeating previous questions.
        - Generate exactly ONE question.
        - Return only the question.
        """

    # Stream the generated question.
    next_question = stream_llm_response(prompt)

    return {
        "current_question": next_question,
        "interview_phase": next_phase,
        "intro_question_number": next_intro_number,
        "question_number": next_main_number,
        "follow_up_count": 0,
        "current_answer": None,
        "current_evaluation": None,
        "conversation_history": conversation_history + [
            {
                "sender": "assistant",
                "message": next_question
            }
        ]
    }
