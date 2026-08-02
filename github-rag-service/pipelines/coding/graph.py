from langgraph.graph import (
    END,
    START,
    StateGraph,
)

from pipelines.coding.nodes import (
    planner_node,
    coding_node,
    approval_node,
    executor_node,
    git_node,
)

from pipelines.coding.router import (
    planner_router,
    approval_router,
    executor_router,
)

from pipelines.coding.state import (
    CodingGraphState,
)


builder = StateGraph(
    CodingGraphState,
)

builder.add_node(
    "planner",
    planner_node,
)

builder.add_node(
    "coding",
    coding_node,
)

builder.add_node(
    "approval",
    approval_node,
)

builder.add_node(
    "executor",
    executor_node,
)

builder.add_node(
    "git",
    git_node,
)

builder.add_edge(
    START,
    "planner",
)

builder.add_conditional_edges(
    "planner",
    planner_router,
    {
        "coding": "coding",
        "end": END,
    },
)

builder.add_edge(
    "coding",
    "approval",
)

builder.add_conditional_edges(
    "approval",
    approval_router,
    {
        "coding": "coding",
        "executor": "executor",
    },
)

builder.add_conditional_edges(
    "executor",
    executor_router,
    {
        "coding": "coding",
        "git": "git",
    },
)

builder.add_edge(
    "git",
    "planner",
)

coding_graph = builder.compile()