
from src.ai.nodes.question_generator import generate_first_question


sample_state = {
    "candidate": {
        "cv_text": "Experienced in Python, FastAPI and PostgreSQL.",
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "professional_description": "Junior developer interested in AI engineering."
    },

    "target_job": {
        "role_title": "Associate AI Engineer",
        "seniority_level": "Junior",
        "role_description": "Develop AI-powered applications and APIs.",
        "required_skills": ["Python", "LangChain", "FastAPI"],
        "responsibilities": ["Build AI applications", "Develop APIs"]
    },

    "interview": {
        "interview_id": 1,
        "interview_type": "technical",
        "difficulty": "medium",
        "question_count": 10
    },

    "conversation_history": [],
    "current_question": None,
    "current_answer": None,
    "current_evaluation": None,
    "question_number": 0,
    "follow_up_count": 0,
    "next_action": None,
    "final_report": None
}


result = generate_first_question(sample_state)

print("\nGenerated Interview Question:")
print(result["current_question"])

print("\nQuestion Number:")
print(result["question_number"])
