
from src.ai.nodes.next_question_generator import generate_next_question


state = {
    "candidate": {
        "cv_text": "Python developer with FastAPI experience.",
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

    "conversation_history": [
        {
            "sender": "assistant",
            "message": "What is FastAPI?"
        },
        {
            "sender": "user",
            "message": "FastAPI is a Python framework."
        }
    ],

    "current_question": "How does FastAPI handle request validation?",

    "current_answer": "It uses Pydantic.",

    "current_evaluation": {
        "score": 75,
        "feedback": "Good basic understanding."
    },

    "evaluation_history": [],

    "question_number": 1,

    "follow_up_count": 1,

    "next_action": "next_question",

    "final_report": None
}


result = generate_next_question(state)

print("Generated Next Question:")
print(result["current_question"])

print("Question Number:")
print(result["question_number"])

print("Follow-up Count:")
print(result["follow_up_count"])
