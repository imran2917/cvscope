import json

from src.ai.llm import llm
from src.ai.state import InterviewState


def generate_final_report(state: InterviewState):

    candidate = state["candidate"]
    target_job = state["target_job"]
    interview = state["interview"]
    evaluation_history = state["evaluation_history"]

    # Calculate overall score
    if evaluation_history:
        total_score = 0

        for evaluation in evaluation_history:
            total_score += evaluation["score"]

        overall_score = round(
            total_score / len(evaluation_history), 2
        )
    else:
        overall_score = 0

    # Calculate average score for each skill
    skill_totals = {}
    skill_counts = {}

    for evaluation in evaluation_history:
        skill_scores = evaluation.get("skill_scores", {})

        for skill, score in skill_scores.items():

            if skill not in skill_totals:
                skill_totals[skill] = 0
                skill_counts[skill] = 0

            skill_totals[skill] += score
            skill_counts[skill] += 1

    skill_analysis = {}

    for skill in skill_totals:
        average = skill_totals[skill] / skill_counts[skill]
        skill_analysis[skill] = round(average, 2)

    # Define the required JSON structure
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

    # Prepare the report prompt
    prompt = f"""
    You are a professional AI interview assessor who evaluates both technical and behavioral interview performance.
    Candidate Profile:
    {candidate}

    Target Job:
    {target_job}

    Interview Details:
    {interview}

    Evaluation History:
    {evaluation_history}

    Generate a final interview report.

    Include:
    Include:
    1. Candidate strengths based on actual technical and behavioral answers.
    2. Candidate weaknesses based on actual technical and behavioral answers.
    3. Practical recommendations related to the target job requirements.
    4. A short overall summary of the candidate's interview performance.
    5. Consider the candidate's experience level when assessing performance.

    Consider both the candidate profile and target job.

    Do not invent experience, skills, or achievements.
    Base your report on the actual interview evaluations.
    If there is insufficient evidence for a point, do not invent it.
    """

    # Ask Groq to generate the structured report
    json_llm = llm.bind(
        response_format=report_schema,
        reasoning_format="hidden"
    )

    response = json_llm.invoke(prompt)

    qualitative_report = json.loads(response.content)

    # Keep the existing final report structure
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