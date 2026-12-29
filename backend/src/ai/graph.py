
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from src.utils.settings import settings
from src.ai.state import InterviewState

from src.ai.nodes.question_generator import generate_first_question
from src.ai.nodes.wait_for_answer import wait_for_answer
from src.ai.nodes.answer_evaluator import(
    evaluate_answer,
    evaluate_communication_answer
)
from src.ai.nodes.decision_node import decide_next_action
from src.ai.nodes.follow_up_generator import generate_follow_up
from src.ai.nodes.next_question_generator import generate_next_question
from src.ai.nodes.report_generator import generate_final_report


workflow = StateGraph(InterviewState)


# Register nodes
workflow.add_node("first_question", generate_first_question)
workflow.add_node("wait_for_answer", wait_for_answer)
workflow.add_node("evaluate_answer", evaluate_answer)
workflow.add_node("evaluate_communication", evaluate_communication_answer)
workflow.add_node("decision", decide_next_action)
workflow.add_node("follow_up", generate_follow_up)
workflow.add_node("next_question", generate_next_question)
workflow.add_node("final_report", generate_final_report)


# Start interview
workflow.add_edge(START, "first_question")
workflow.add_edge("first_question", "wait_for_answer")


# Route answer according to interview phase
def route_after_answer(state: InterviewState):
    if state["interview_phase"] == "intro":
        return "evaluate_communication"
    return "evaluate_answer"

workflow.add_conditional_edges(
    "wait_for_answer",
    route_after_answer,
    {
        "evaluate_communication": "evaluate_communication",
        "evaluate_answer": "evaluate_answer"
    }
)


# Evaluate main interview answers
workflow.add_edge("evaluate_answer", "decision")
workflow.add_edge("evaluate_communication", "next_question")

# Route after evaluation
def route_after_decision(state: InterviewState):
    return state["next_action"]


workflow.add_conditional_edges(
    "decision",
    route_after_decision,
    {
        "follow_up": "follow_up",
        "next_question": "next_question",
        "generate_report": "final_report"
    }
)


# Continue interview
workflow.add_edge("follow_up", "wait_for_answer")
workflow.add_edge("next_question", "wait_for_answer")

workflow.add_edge("final_report", END)


# PostgreSQL connection pool
connection_pool = ConnectionPool(
    conninfo=settings.DATABASE_URL,
    max_size=10,
    kwargs={
        "autocommit": True,
        "row_factory": dict_row,
        "prepare_threshold": 0
    }
)


# Save and restore graph state
checkpointer = PostgresSaver(connection_pool)
checkpointer.setup()

interview_graph = workflow.compile(checkpointer=checkpointer)

print(interview_graph)
