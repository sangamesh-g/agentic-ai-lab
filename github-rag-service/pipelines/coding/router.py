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

    if state["current_task"] is None:
        raise RuntimeError(
            "Planner returned invalid next_task_id."
        )

    planner = state["planner_response"]

    if planner and planner.completed:
        return "end"

    return "coding"


def approval_router(state):

    if state["last_failed_node"] == "approval":
        return "approval"

    return "executor"


def executor_router(
    state: CodingGraphState,
):

    if state["last_failed_node"] == "executor":
        return "executor"

    result = state.get(
        "execution_result",
    )

    if (
        result
        and result.success
    ):
        return "git"

    return "coding"


def git_router(
    state: CodingGraphState,
) -> str:

    if state["last_failed_node"] == "git":
        return "git"

    return "planner"

