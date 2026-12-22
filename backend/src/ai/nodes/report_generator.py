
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

    # Generate qualitative report
    prompt = f"""
    You are a professional AI interview assessor.

    Candidate Profile:
    {candidate}

    Target Job:
    {target_job}

    Interview Details:
    {interview}

    Evaluation History:
    {evaluation_history}

    Generate the following:

    1. Strengths based on actual answers.
    2. Weaknesses based on actual answers.
    3. Practical improvement recommendations.
    4. A professional overall summary.

    Return this JSON structure:

    {{
        "strengths": ["Strength 1"],
        "weaknesses": ["Weakness 1"],
        "recommendations": ["Recommendation 1"],
        "summary": "Overall interview assessment."
    }}

    Rules:
    - Do not invent candidate experience.
    - Consider the target job requirements.
    - Base everything on actual evaluations.
    - Return all four fields.
    - Return JSON only without Markdown.
    """

    # Ask Groq to return valid JSON
    json_llm = llm.bind(
        response_format={"type": "json_object"}
    )

    response = json_llm.invoke(prompt)

    # Convert JSON response into a dictionary
    qualitative_report = json.loads(response.content)

    # Combine calculated scores and AI feedback
    final_report = {
        "overall_score": overall_score,
        "strengths": qualitative_report.get("strengths", []),
        "weaknesses": qualitative_report.get("weaknesses", []),
        "skill_analysis": skill_analysis,
        "recommendations": qualitative_report.get("recommendations", []),
        "summary": qualitative_report.get(
            "summary",
            "Report summary was not generated."
        )
    }

    return {
        "final_report": final_report
    }
