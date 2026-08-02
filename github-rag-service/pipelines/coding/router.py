from pipelines.coding.state import (
    CodingGraphState,
)


def planner_router(
    state: CodingGraphState,
) -> str:

    if state["completed"]:
        return "end"

    return "coding"


def approval_router(
    state: CodingGraphState,
) -> str:

    if state["approved"]:
        return "executor"

    return "coding"


def executor_router(
    state: CodingGraphState,
) -> str:

    if state["file_errors"]:
        return "coding"

    return "git"

def git_router(
    state: CodingGraphState,
) -> str:

    # if state["file_errors"]:
    #     return "coding"

    return "end"

