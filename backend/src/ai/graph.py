
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from src.utils.settings import settings
from src.ai.state import InterviewState

from src.ai.nodes.question_generator import generate_first_question
from src.ai.nodes.wait_for_answer import wait_for_answer
from src.ai.nodes.answer_evaluator import evaluate_answer
from src.ai.nodes.decision_node import decide_next_action
from src.ai.nodes.follow_up_generator import generate_follow_up
from src.ai.nodes.next_question_generator import generate_next_question
from src.ai.nodes.report_generator import generate_final_report


# Create the workflow
workflow = StateGraph(InterviewState)


# Register all nodes
workflow.add_node("first_question", generate_first_question)
workflow.add_node("wait_for_answer", wait_for_answer)
workflow.add_node("evaluate_answer", evaluate_answer)
workflow.add_node("decision", decide_next_action)
workflow.add_node("follow_up", generate_follow_up)
workflow.add_node("next_question", generate_next_question)
workflow.add_node("final_report", generate_final_report)


# Define workflow connections
workflow.add_edge(START, "first_question")

workflow.add_edge("first_question", "wait_for_answer")
workflow.add_edge("wait_for_answer", "evaluate_answer")
workflow.add_edge("evaluate_answer", "decision")


# Decide the next action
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


workflow.add_edge("follow_up", "wait_for_answer")
workflow.add_edge("next_question", "wait_for_answer")
workflow.add_edge("final_report", END)


# Create PostgreSQL connection pool
connection_pool = ConnectionPool(
    conninfo=settings.DATABASE_URL,
    max_size=10,
    kwargs={
        "autocommit": True,
        "row_factory": dict_row,
        "prepare_threshold": 0
    }
)


# Create PostgreSQL checkpointer
checkpointer = PostgresSaver(connection_pool)

# Create checkpoint tables if they do not exist
checkpointer.setup()


# Compile the workflow
interview_graph = workflow.compile(checkpointer=checkpointer)
print(interview_graph)