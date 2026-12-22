from src.ai.nodes.answer_evaluator import evaluate_answer


test_state = {
    "candidate": {
        "cv_text": "Python developer with experience in FastAPI.",
        "skills": ["Python", "FastAPI", "SQL"],
        "professional_description": "Junior backend developer."
    },

    "target_job": {
        "role_title": "Python Backend Developer",
        "seniority_level": "Junior",
        "role_description": "Develop backend APIs using Python.",
        "required_skills": ["Python", "FastAPI", "SQL"],
        "responsibilities": ["Build and maintain REST APIs."]
    },

    "interview": {
        "interview_id": 1,
        "interview_type": "technical",
        "difficulty": "medium",
        "question_count": 5
    },

    "conversation_history": [],

    "current_question": "What is FastAPI, and why is it used?",
    "current_answer": "FastAPI is a Python framework used to build APIs. It supports automatic API documentation, data validation, and asynchronous programming.",

    "current_evaluation": None,
    "question_number": 1,
    "follow_up_count": 0,
    "next_action": None,
    "final_report": None
}


result = evaluate_answer(test_state)

print("\nAnswer Evaluation:")
print(result["current_evaluation"])