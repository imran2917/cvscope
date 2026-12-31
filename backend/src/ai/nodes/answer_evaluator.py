import json
import logging

from src.ai.llm import llm
from src.ai.schemas.evaluation import (
    CommunicationEvaluationResponse,
    EvaluationResponse,
)
from src.ai.state import InterviewState

logger = logging.getLogger(__name__)

SKIP_PHRASES = {
    "i don't know",
    "i dont know",
    "don't know",
    "dont know",
    "no",
    "skip",
}
COMMUNICATION_CRITERIA = ("clarity", "fluency", "confidence", "relevance", "structure")


def _is_empty_answer(answer: str | None) -> bool:
    return not answer or answer.strip().lower() in SKIP_PHRASES


def _invoke_json(prompt: str) -> dict:
    json_llm = llm.bind(response_format={"type": "json_object"})
    response = json_llm.invoke(prompt)
    return json.loads(response.content)


def _clamp_score(value) -> float:
    if isinstance(value, (int, float)):
        return max(0.0, min(100.0, float(value)))
    return 0.0


def _clean_technical_evaluation(result: dict) -> dict:
    skill_scores = dict(result.get("skill_scores") or {})
    clean_improvements: list[str] = []

    # Some LLM outputs occasionally nest skill score dicts inside improvements.
    for item in result.get("improvements") or []:
        if isinstance(item, dict):
            skill_scores.update(item)
        elif isinstance(item, str) and item != "skill_scores":
            clean_improvements.append(item)

    clean_skill_scores = {
        skill: _clamp_score(score)
        for skill, score in skill_scores.items()
        if isinstance(score, (int, float))
    }

    payload = {
        "score": _clamp_score(result.get("score", 0)),
        "feedback": str(result.get("feedback", "")),
        "strengths": [item for item in (result.get("strengths") or []) if isinstance(item, str)],
        "improvements": clean_improvements,
        "skill_scores": clean_skill_scores,
    }
    return EvaluationResponse.model_validate(payload).model_dump()


def evaluate_answer(state: InterviewState) -> dict:
    answer = state["current_answer"]

    if _is_empty_answer(answer):
        evaluation = {
            "score": 0,
            "feedback": "The candidate could not provide an answer.",
            "strengths": [],
            "improvements": ["Study the topic and practice explaining it."],
            "skill_scores": {},
        }
    else:
        prompt = f"""
You are an experienced professional interviewer who evaluates both technical and behavioral interview answers.
Evaluate the candidate's actual answer.

Question: {state["current_question"]}
Answer: {answer}
Candidate Profile: {state["candidate"]}
Target Job: {state["target_job"]}
Interview Settings: {state["interview"]}
Previous Conversation: {state["conversation_history"]}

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
    "skill_scores": {{"Python": 50, "FastAPI": 40}}
}}
""".strip()

        try:
            evaluation = _clean_technical_evaluation(_invoke_json(prompt))
        except Exception as error:
            logger.warning("Technical evaluation parsing failed: %s", error)
            evaluation = {
                "score": 0,
                "feedback": "Evaluation could not be parsed reliably.",
                "strengths": [],
                "improvements": ["Try giving a clearer, more structured answer."],
                "skill_scores": {},
            }

    return {
        "current_evaluation": evaluation,
        "evaluation_history": state["evaluation_history"] + [evaluation],
    }


def evaluate_communication_answer(state: InterviewState) -> dict:
    answer = state["current_answer"]

    if _is_empty_answer(answer):
        evaluation = {
            **{metric: 0 for metric in COMMUNICATION_CRITERIA},
            "feedback": "The candidate did not provide an answer.",
        }
    else:
        prompt = f"""
You are a professional interview communication assessor.
Evaluate the candidate's written answer.

Question: {state["current_question"]}
Answer: {answer}

Evaluate these five communication criteria (0 to 100):
1. Clarity: Is the answer easy to understand?
2. Fluency: Does the written response flow naturally?
3. Confidence: Does the wording communicate assurance?
4. Relevance: Does the answer address the question?
5. Structure: Is the answer organized logically?

Rules:
- Evaluate only the written response.
- Do not claim to measure actual voice fluency, pronunciation, pauses, or vocal confidence.
- Do not invent information.
- Keep feedback short and specific.

Return JSON with exactly these fields:
{{
    "clarity": 80,
    "fluency": 75,
    "confidence": 70,
    "relevance": 85,
    "structure": 80,
    "feedback": "Short communication feedback"
}}
""".strip()

        try:
            result = _invoke_json(prompt)
            payload = {
                **{metric: _clamp_score(result.get(metric, 0)) for metric in COMMUNICATION_CRITERIA},
                "feedback": str(result.get("feedback", "")),
            }
            evaluation = CommunicationEvaluationResponse.model_validate(payload).model_dump()
        except Exception as error:
            logger.warning("Communication evaluation parsing failed: %s", error)
            evaluation = {
                **{metric: 0 for metric in COMMUNICATION_CRITERIA},
                "feedback": "Communication evaluation could not be parsed reliably.",
            }

    history = state.get("communication_evaluation_history", [])
    return {"communication_evaluation_history": history + [evaluation]}
