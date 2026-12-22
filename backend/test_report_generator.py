
from src.ai.nodes.report_generator import generate_final_report


state = {
    "candidate": {
        "cv_text": "Python developer with FastAPI and SQL experience.",
        "skills": ["Python", "FastAPI", "SQL"],
        "professional_description": "Junior Python developer."
    },

    "target_job": {
        "role_title": "Junior Python Developer",
        "seniority_level": "Junior",
        "role_description": "Develop backend APIs.",
        "required_skills": ["Python", "FastAPI", "SQL"],
        "responsibilities": ["Build REST APIs", "Work with databases"]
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
            "message": "FastAPI is a Python framework for building APIs."
        },
        {
            "sender": "assistant",
            "message": "How does FastAPI handle request validation?"
        },
        {
            "sender": "user",
            "message": "It uses Pydantic models."
        }
    ],

    "current_question": "How does FastAPI handle request validation?",

    "current_answer": "It uses Pydantic models.",

    "current_evaluation": {
        "score": 80,
        "feedback": "Good understanding of FastAPI.",
        "strengths": ["Correct explanation"],
        "improvements": ["Provide practical examples"],
        "skill_scores": {"FastAPI": 80}
    },

    "evaluation_history": [
        {
            "score": 80,
            "feedback": "Good understanding of FastAPI.",
            "strengths": ["Correct explanation"],
            "improvements": ["Provide practical examples"],
            "skill_scores": {"FastAPI": 80}
        },
        {
            "score": 75,
            "feedback": "Good basic Python knowledge.",
            "strengths": ["Understands Python"],
            "improvements": ["Explain practical applications"],
            "skill_scores": {"Python": 75}
        }
    ],

    "question_number": 5,

    "follow_up_count": 0,

    "next_action": "generate_report",

    "final_report": None
}


result = generate_final_report(state)

print("\nFINAL INTERVIEW REPORT")
print("----------------------")

for key, value in result["final_report"].items():
    print(f"\n{key}:")
    print(value)
