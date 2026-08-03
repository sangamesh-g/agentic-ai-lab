from pipelines.coding.state import (
    CodingGraphState,
)

def retrival_router(
    state: CodingGraphState,
) -> str:

    if state["retrival_response"]:
        return "planner"

    return "retrival"

def planner_router(
    state: CodingGraphState,
) -> str:

    planner = state["planner_response"]

    if planner and planner.completed:
        return "end"

    return "coding"


def approval_router(
    state: CodingGraphState,
) -> str:

    if state["approval"] and state["approval"].approved:
        return "executor"

    return "coding"


def executor_router(
    state: CodingGraphState,
) -> str:

    result = state["execution_result"]

    if result and result.errors:
        return "coding"

    return "git"

def git_router(
    state: CodingGraphState,
) -> str:

    # if state["file_errors"]:
    #     return "coding"

    return "end"

