import json

from src.ai.llm import llm
from src.ai.state import InterviewState


def generate_final_report(state: InterviewState):

    candidate = state["candidate"]
    target_job = state["target_job"]
    interview = state["interview"]
    evaluation_history = state["evaluation_history"]

    # Calculate overall technical score.
    if evaluation_history:
        total_score = sum(
            evaluation["score"] for evaluation in evaluation_history
        )
        overall_score = round(
            total_score / len(evaluation_history), 2
        )
    else:
        overall_score = 0

    # Calculate average score for each skill.
    skill_totals = {}
    skill_counts = {}

    for evaluation in evaluation_history:
        skill_scores = evaluation.get("skill_scores", {})

        for skill, score in skill_scores.items():
            skill_totals[skill] = skill_totals.get(skill, 0) + score
            skill_counts[skill] = skill_counts.get(skill, 0) + 1

    skill_analysis = {}

    for skill, total in skill_totals.items():
        average = total / skill_counts[skill]
        skill_analysis[skill] = round(average, 2)

    # Define required JSON structure.
    report_schema = {
        "type": "json_schema",
        "json_schema": {
            "name": "interview_report",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "strengths": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "weaknesses": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "recommendations": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "summary": {
                        "type": "string"
                    }
                },
                "required": [
                    "strengths",
                    "weaknesses",
                    "recommendations",
                    "summary"
                ],
                "additionalProperties": False
            }
        }
    }

    prompt = f"""
You are a professional AI interview assessor.

Analyze the candidate's actual technical interview performance.

CANDIDATE PROFILE:
{candidate}

TARGET JOB:
{target_job}

INTERVIEW DETAILS:
{interview}

TECHNICAL EVALUATION HISTORY:
{evaluation_history}

Generate a final interview report.

You MUST return all four required fields:

1. strengths:
   A list of strengths demonstrated in actual answers.

2. weaknesses:
   A list of areas needing improvement.

3. recommendations:
   Practical recommendations related to the target job.

4. summary:
   A short overall summary.

Rules:
- Return all four fields.
- Every list item must be a string.
- Summary must be a string.
- Consider the candidate's experience level.
- Use actual evaluation results as evidence.
- Do not invent skills or achievements.
- Do not return additional fields.
"""

    json_llm = llm.bind(
        response_format=report_schema,
        reasoning_format="hidden"
    )

    qualitative_report = None

    # Try generating the report twice.
    for attempt in range(2):
        try:
            retry_prompt = prompt

            if attempt == 1:
                retry_prompt += """
Return a complete JSON object.
Do not omit strengths, weaknesses,
recommendations, or summary.
"""

            response = json_llm.invoke(retry_prompt)
            result = json.loads(response.content)

            required_fields = [
                "strengths",
                "weaknesses",
                "recommendations",
                "summary"
            ]

            if not all(field in result for field in required_fields):
                raise ValueError("Report is missing required fields.")

            for field in [
                "strengths",
                "weaknesses",
                "recommendations"
            ]:
                if not isinstance(result[field], list):
                    raise ValueError(f"{field} must be a list.")

                if not all(
                    isinstance(item, str) for item in result[field]
                ):
                    raise ValueError(f"{field} must contain strings.")

            if not isinstance(result["summary"], str):
                raise ValueError("Summary must be a string.")

            qualitative_report = result
            break

        except Exception as error:
            print(
                f"Report generation attempt {attempt + 1} failed: {error}"
            )

    # Create a fallback report if LLM generation fails.
    if qualitative_report is None:

        strengths = []
        weaknesses = []
        recommendations = []

        scores = list(skill_analysis.values())

        # First identify skills scoring 70 or above.
        for skill, score in skill_analysis.items():

            if score >= 70:
                strengths.append(
                    f"Demonstrated strong performance in {skill} "
                    f"with an average score of {score}."
                )

            elif score < 60:
                weaknesses.append(
                    f"Needs improvement in {skill}; "
                    f"the average score was {score}."
                )

                recommendations.append(
                    f"Practice {skill} and improve its practical application."
                )

        # If no skill reached 70, identify comparative strengths.
        if not strengths and scores:

            highest_score = max(scores)

            for skill, score in skill_analysis.items():

                if score >= 60 and score >= highest_score - 10:
                    strengths.append(
                        f"Comparatively stronger performance in {skill} "
                        f"with an average score of {score}. "
                        "Further practice is needed to improve proficiency."
                    )

        # Handle cases where no skill scores are available.
        if not skill_analysis:
            weaknesses.append(
                "Skill-level performance data was not available."
            )

            recommendations.append(
                "Review technical answers to identify skill-level "
                "improvement areas."
            )

        qualitative_report = {
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendations": recommendations,
            "summary": (
                f"The candidate completed {len(evaluation_history)} "
                f"technical evaluations with an overall score of "
                f"{overall_score} out of 100. "
                "This report uses calculated skill averages because "
                "the AI-generated qualitative report was unavailable."
            )
        }

    # Keep the existing final report structure.
    final_report = {
        "overall_score": overall_score,
        "strengths": qualitative_report["strengths"],
        "weaknesses": qualitative_report["weaknesses"],
        "skill_analysis": skill_analysis,
        "recommendations": qualitative_report["recommendations"],
        "summary": qualitative_report["summary"]
    }

    return {
        "final_report": final_report
    }
