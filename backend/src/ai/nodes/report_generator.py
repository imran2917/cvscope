import json
import logging

from src.ai.llm import llm
from src.ai.state import InterviewState

logger = logging.getLogger(__name__)

REQUIRED_FIELDS = ("strengths", "weaknesses", "recommendations", "summary")
LIST_FIELDS = ("strengths", "weaknesses", "recommendations")

REPORT_JSON_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "interview_report",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "strengths": {"type": "array", "items": {"type": "string"}},
                "weaknesses": {"type": "array", "items": {"type": "string"}},
                "recommendations": {"type": "array", "items": {"type": "string"}},
                "summary": {"type": "string"},
            },
            "required": list(REQUIRED_FIELDS),
            "additionalProperties": False,
        },
    },
}


def _compute_overall_score(evaluation_history: list[dict]) -> float:
    if not evaluation_history:
        return 0
    return round(sum(item["score"] for item in evaluation_history) / len(evaluation_history), 2)


def _compute_skill_analysis(evaluation_history: list[dict]) -> dict[str, float]:
    totals: dict[str, float] = {}
    counts: dict[str, int] = {}

    for evaluation in evaluation_history:
        for skill, score in evaluation.get("skill_scores", {}).items():
            totals[skill] = totals.get(skill, 0) + score
            counts[skill] = counts.get(skill, 0) + 1

    return {skill: round(total / counts[skill], 2) for skill, total in totals.items()}


def _validate_report_payload(result: dict) -> dict:
    if not all(field in result for field in REQUIRED_FIELDS):
        raise ValueError("Report is missing required fields.")

    for field in LIST_FIELDS:
        if not isinstance(result[field], list) or not all(isinstance(item, str) for item in result[field]):
            raise ValueError(f"{field} must be a list of strings.")

    if not isinstance(result["summary"], str):
        raise ValueError("Summary must be a string.")

    return result


def _build_fallback_report(overall_score: float, skill_analysis: dict[str, float], eval_count: int) -> dict:
    strengths: list[str] = []
    weaknesses: list[str] = []
    recommendations: list[str] = []

    for skill, score in skill_analysis.items():
        if score >= 70:
            strengths.append(f"Demonstrated strong performance in {skill} with an average score of {score}.")
        elif score < 60:
            weaknesses.append(f"Needs improvement in {skill}; the average score was {score}.")
            recommendations.append(f"Practice {skill} and improve its practical application.")

    if not strengths and skill_analysis:
        highest_score = max(skill_analysis.values())
        for skill, score in skill_analysis.items():
            if score >= 60 and score >= highest_score - 10:
                strengths.append(
                    f"Comparatively stronger performance in {skill} with an average score of {score}. "
                    "Further practice is needed to improve proficiency."
                )

    if not skill_analysis:
        weaknesses.append("Skill-level performance data was not available.")
        recommendations.append("Review technical answers to identify skill-level improvement areas.")

    return {
        "strengths": strengths,
        "weaknesses": weaknesses,
        "recommendations": recommendations,
        "summary": (
            f"The candidate completed {eval_count} technical evaluations with an overall score of "
            f"{overall_score} out of 100. This report uses calculated skill averages because "
            "the AI-generated qualitative report was unavailable."
        ),
    }


def generate_final_report(state: InterviewState) -> dict:
    evaluation_history = state["evaluation_history"]
    overall_score = _compute_overall_score(evaluation_history)
    skill_analysis = _compute_skill_analysis(evaluation_history)

    prompt = f"""
You are a professional AI interview assessor.
Analyze the candidate's actual technical interview performance.

CANDIDATE PROFILE: {state["candidate"]}
TARGET JOB: {state["target_job"]}
INTERVIEW DETAILS: {state["interview"]}
TECHNICAL EVALUATION HISTORY: {evaluation_history}

Generate a final interview report with all four required fields:
1. strengths: list of strings demonstrated in actual answers.
2. weaknesses: list of strings needing improvement.
3. recommendations: list of practical strings related to the target job.
4. summary: a short overall summary string.

Rules:
- Consider the candidate's experience level.
- Use actual evaluation results as evidence.
- Do not invent skills or achievements.
- Do not return additional fields.
""".strip()

    json_llm = llm.bind(response_format=REPORT_JSON_SCHEMA, reasoning_format="hidden")
    qualitative_report = None

    for attempt in range(2):
        try:
            current_prompt = prompt
            if attempt == 1:
                current_prompt += "\n\nReturn a complete JSON object with strengths, weaknesses, recommendations, and summary."
            response = json_llm.invoke(current_prompt)
            qualitative_report = _validate_report_payload(json.loads(response.content))
            break
        except Exception as error:
            logger.warning("Report generation attempt %d failed: %s", attempt + 1, error)

    if qualitative_report is None:
        qualitative_report = _build_fallback_report(overall_score, skill_analysis, len(evaluation_history))

    return {
        "final_report": {
            "overall_score": overall_score,
            "strengths": qualitative_report["strengths"],
            "weaknesses": qualitative_report["weaknesses"],
            "skill_analysis": skill_analysis,
            "recommendations": qualitative_report["recommendations"],
            "summary": qualitative_report["summary"],
        }
    }
