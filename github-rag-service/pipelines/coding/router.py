from pipelines.coding.state import (
    CodingGraphState,
)

def retrieval_router(
    state: CodingGraphState,
) -> str:

    if state["last_failed_node"] == "retrieval":
        return "retrieval"

    if state["retrieval_response"]:
        return "planner"

    return "retrieval"

def planner_router(
    state: CodingGraphState,
) -> str:

    if state["last_failed_node"] == "planner":
        return "planner"

    planner = state["planner_response"]

    if planner and planner.completed:
        return "end"

    return "coding"


def approval_router(
    state: CodingGraphState,
) -> str:

    review = state.get("review_decision")

    if review and review.approved:
        return "executor"

    return "coding"


def executor_router(
    state: CodingGraphState,
) -> str:

    if state["last_failed_node"] == "executor":
        return "executor"

    review = state["review_decision"]

    if review and review.approved:
        return "executor"

    return "coding"


def git_router(
    state: CodingGraphState,
) -> str:

    if state["last_failed_node"] == "git":
        return "git"

    planner = state.get("planner_response")

    if planner and planner.completed:
        return "end"

    return "planner"

