from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from src.ai.nodes.answer_evaluator import evaluate_answer, evaluate_communication_answer
from src.ai.nodes.decision_node import decide_next_action
from src.ai.nodes.follow_up_generator import generate_follow_up
from src.ai.nodes.next_question_generator import generate_next_question
from src.ai.nodes.question_generator import generate_first_question
from src.ai.nodes.report_generator import generate_final_report
from src.ai.nodes.wait_for_answer import wait_for_answer
from src.ai.state import InterviewState
from src.utils.settings import settings


def route_after_answer(state: InterviewState) -> str:
    if state["interview_phase"] == "intro":
        return "evaluate_communication"
    return "evaluate_answer"


def route_after_decision(state: InterviewState) -> str:
    return state["next_action"]


def build_interview_graph():
    workflow = StateGraph(InterviewState)

    workflow.add_node("first_question", generate_first_question)
    workflow.add_node("wait_for_answer", wait_for_answer)
    workflow.add_node("evaluate_answer", evaluate_answer)
    workflow.add_node("evaluate_communication", evaluate_communication_answer)
    workflow.add_node("decision", decide_next_action)
    workflow.add_node("follow_up", generate_follow_up)
    workflow.add_node("next_question", generate_next_question)
    workflow.add_node("final_report", generate_final_report)

    workflow.add_edge(START, "first_question")
    workflow.add_edge("first_question", "wait_for_answer")

    workflow.add_conditional_edges(
        "wait_for_answer",
        route_after_answer,
        {
            "evaluate_communication": "evaluate_communication",
            "evaluate_answer": "evaluate_answer",
        },
    )

    workflow.add_edge("evaluate_answer", "decision")
    workflow.add_edge("evaluate_communication", "next_question")

    workflow.add_conditional_edges(
        "decision",
        route_after_decision,
        {
            "follow_up": "follow_up",
            "next_question": "next_question",
            "generate_report": "final_report",
        },
    )

    workflow.add_edge("follow_up", "wait_for_answer")
    workflow.add_edge("next_question", "wait_for_answer")
    workflow.add_edge("final_report", END)

    connection_pool = ConnectionPool(
        conninfo=settings.DATABASE_URL,
        max_size=10,
        kwargs={
            "autocommit": True,
            "row_factory": dict_row,
            "prepare_threshold": 0,
        },
    )
    checkpointer = PostgresSaver(connection_pool)
    checkpointer.setup()

    return workflow.compile(checkpointer=checkpointer)


interview_graph = build_interview_graph()
