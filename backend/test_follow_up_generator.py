
from src.ai.nodes.follow_up_generator import generate_follow_up


state = {
    "candidate": {
        "cv_text": "Python developer with basic FastAPI experience.",
        "skills": ["Python", "FastAPI", "SQL"],
        "professional_description": "Junior Python developer."
    },

    "target_job": {
        "role_title": "Junior Python Developer",
        "seniority_level": "Junior",
        "role_description": "Develop backend APIs.",
        "required_skills": ["Python", "FastAPI", "SQL"],
        "responsibilities": ["Build REST APIs"]
    },

    "interview": {
        "interview_id": 1,
        "interview_type": "technical",
        "difficulty": "medium",
        "question_count": 5
    },

    "conversation_history": [],

    "current_question": "What is FastAPI?",

    "current_answer": "FastAPI is a Python framework.",

    "current_evaluation": {
        "score": 45,
        "feedback": "The answer needs more technical detail.",
        "strengths": ["Correct basic definition"],
        "improvements": ["Explain validation and dependency injection"],
        "skill_scores": {"FastAPI": 45}
    },

    "evaluation_history": [],

    "question_number": 1,

    "follow_up_count": 0,

    "next_action": "follow_up",

    "final_report": None
}


result = generate_follow_up(state)

print("Generated Follow-up Question:")
print(result["current_question"])

print("Follow-up Count:")
print(result["follow_up_count"])

print("Question Number:")
print(state["question_number"])
