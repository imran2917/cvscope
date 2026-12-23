
import json

from src.ai.llm import llm
from src.ai.state import InterviewState
from src.ai.schemas.evaluation import EvaluationResponse


def evaluate_answer(state: InterviewState):

    question = state["current_question"]
    answer = state["current_answer"]

    candidate = state["candidate"]
    target_job = state["target_job"]
    interview = state["interview"]
    history = state["conversation_history"]

    # Handle empty or unknown answers
    if not answer or answer.strip().lower() in [
        "i don't know",
        "i dont know",
        "don't know",
        "dont know",
        "no",
        "skip"
    ]:

        evaluation = {
            "score": 0,
            "feedback": "The candidate could not provide an answer.",
            "strengths": [],
            "improvements": [
                "Study the topic and practice explaining it."
            ],
            "skill_scores": {}
        }

    else:

        prompt = f"""
        You are an experienced professional interviewer who evaluates both technical and behavioral interview answers.
        Evaluate the candidate's actual answer.

        Question:
        {question}

        Answer:
        {answer}

        Candidate Profile:
        {candidate}

        Target Job:
        {target_job}

        Interview Settings:
        {interview}

        Previous Conversation:
        {history}

        Evaluate:
        Evaluate:
            1. Technical correctness or behavioral relevance, depending on the question.
            2. Relevance to the target job.
            3. Explanation depth and clarity.
            4. Practical understanding and problem-solving ability.
            5. Relevant skills required for the target job.
            6. Answer quality according to the candidate's experience level.

        Rules:
        - Score must be between 0 and 100.
        - Evaluate actual knowledge, not just mentioned technologies.
        - Do not invent candidate experience.
        - Evaluate only relevant skills.
        - strengths must contain strings.
        - improvements must contain strings.
        - skill_scores must be a separate JSON object.
        - Include all five fields.

        Return this JSON structure:

        {{
            "score": 50,
            "feedback": "Evaluation feedback",
            "strengths": ["Strength"],
            "improvements": ["Improvement"],
            "skill_scores": {{
                "Python": 50,
                "FastAPI": 40
            }}
        }}
        """

        # Ask Groq to return JSON
        json_llm = llm.bind(
            response_format={"type": "json_object"}
        )

        response = json_llm.invoke(prompt)

        # Convert JSON text into a Python dictionary
        result = json.loads(response.content)

        # Get skill scores
        skill_scores = result.get("skill_scores", {})

        improvements = result.get("improvements", [])

        clean_improvements = []

        # Recover skill scores if they appear inside improvements
        for item in improvements:

            if isinstance(item, dict):
                skill_scores.update(item)

            elif isinstance(item, str):
                if item != "skill_scores":
                    clean_improvements.append(item)

        # Keep only valid numeric skill scores
        clean_skill_scores = {}

        for skill, score in skill_scores.items():

            if isinstance(score, (int, float)):
                clean_skill_scores[skill] = float(score)

        # Prepare clean evaluation data
        evaluation_data = {
            "score": result.get("score", 0),
            "feedback": result.get("feedback", ""),
            "strengths": [
                item for item in result.get("strengths", [])
                if isinstance(item, str)
            ],
            "improvements": clean_improvements,
            "skill_scores": clean_skill_scores
        }

        # Validate using Pydantic
        evaluation = EvaluationResponse.model_validate(
            evaluation_data
        ).model_dump()

    return {
        "current_evaluation": evaluation,
        "evaluation_history": state["evaluation_history"] + [evaluation]
    }
