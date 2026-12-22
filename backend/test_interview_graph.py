
from src.ai.graph import interview_graph
from langgraph.types import Command


# Sample interview data
initial_state = {
    "candidate": {
        "cv_text": "Python developer with experience in FastAPI.",
        "skills": ["Python", "FastAPI", "SQL"],
        "professional_description": "Junior Python developer."
    },

    "target_job": {
        "role_title": "Junior AI Engineer",
        "seniority_level": "Junior",
        "role_description": "Develop Python APIs and AI applications.",
        "required_skills": ["Python", "FastAPI", "LangChain"],
        "responsibilities": ["Build APIs", "Work with AI applications"]
    },

    "interview": {
        "interview_id": 999,
        "interview_type": "technical",
        "difficulty": "medium",
        "question_count": 5
    },

    "conversation_history": [],
    "current_question": None,
    "current_answer": None,
    "current_evaluation": None,
    "evaluation_history": [],
    "question_number": 0,
    "follow_up_count": 0,
    "next_action": None,
    "final_report": None
}


# Unique interview thread
config = {
    "configurable": {
        "thread_id": "test-interview-999"
    }
}


# Start the interview
result = interview_graph.invoke(initial_state, config)


# Continue while the graph is waiting for an answer
while result.get("__interrupt__"):

    print("\nInterview Question:")
    print(result["current_question"])

    answer = input("\nYour Answer: ")

    result = interview_graph.invoke(
        Command(resume=answer),
        config
    )


# Display all evaluations
print("\nEvaluation History:")

for evaluation in result["evaluation_history"]:
    print(evaluation)


# Display final report
print("\nFinal Interview Report:")
print(result["final_report"])


# Display complete conversation
print("\nComplete Conversation History:")

for message in result["conversation_history"]:
    print(message["sender"], ":", message["message"])
