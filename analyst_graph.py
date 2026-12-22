from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from analyst_v2 import AnalystV2
from sql_guard import SQLValidationError, validate_sql


class AnalysisState(TypedDict, total=False):
    question: str
    candidate_sql: str
    validated_sql: str
    attempts: int
    error: str
    status: str


def build_planning_graph(
    analyst: AnalystV2,
    max_attempts: int = 3,
):
    """Build a bounded SQL planning and correction graph."""

    if max_attempts < 1:
        raise ValueError("At least one attempt is required.")

    def generate_sql(state: AnalysisState) -> dict:
        question = state["question"]

        if state.get("error"):
            question += (
                "\n\nThe previous SQL proposal was rejected."
                f"\nPrevious SQL: {state.get('candidate_sql', '')}"
                f"\nValidation error: {state['error']}"
                "\nCorrect the query without changing the "
                "original analytical intent."
            )

        sql = analyst.sql_generator(
            question,
            analyst.schema,
        )

        return {
            "candidate_sql": sql,
            "attempts": state.get("attempts", 0) + 1,
            "status": "generated",
        }

    def validate_query(state: AnalysisState) -> dict:
        try:
            sql = validate_sql(
                state["candidate_sql"],
                max_rows=100,
            )

            return {
                "validated_sql": sql,
                "error": "",
                "status": "approved_for_review",
            }

        except SQLValidationError as error:
            return {
                "validated_sql": "",
                "error": str(error),
                "status": "rejected",
            }

    def route_after_validation(state: AnalysisState) -> str:
        if state["status"] == "approved_for_review":
            return "finish"

        if state["attempts"] >= max_attempts:
            return "finish"

        return "retry"

    workflow = StateGraph(AnalysisState)

    workflow.add_node("generate_sql", generate_sql)
    workflow.add_node("validate_query", validate_query)

    workflow.add_edge(START, "generate_sql")
    workflow.add_edge("generate_sql", "validate_query")

    workflow.add_conditional_edges(
        "validate_query",
        route_after_validation,
        {
            "retry": "generate_sql",
            "finish": END,
        },
    )

    return workflow.compile()


def plan_with_graph(
    analyst: AnalystV2,
    question: str,
    max_attempts: int = 3,
) -> dict:
    """Run the bounded query planning workflow."""

    if analyst.profile is None:
        raise ValueError("Load a dataset first.")

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    graph = build_planning_graph(
        analyst,
        max_attempts=max_attempts,
    )

    return graph.invoke(
        {
            "question": question,
            "attempts": 0,
            "error": "",
            "status": "pending",
        }
    )