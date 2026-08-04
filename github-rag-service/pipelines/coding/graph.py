from langgraph.graph import (
    END,
    START,
    StateGraph,
)

from pipelines.coding.router import (
    retrieval_router,
    planner_router,
    approval_router,
    executor_router,
    git_router
)

from pipelines.coding.state import (
    CodingGraphState,
)

def build_graph(
        nodes,
        checkpointer=None
    ):
        
    builder = StateGraph(
        CodingGraphState,
    )

    builder.add_node(
        "retrieval",
        nodes.retrieval_node,
    )

    builder.add_node(
        "planner",
        nodes.planner_node,
    )

    builder.add_node(
        "coding",
        nodes.coding_node,
    )

    builder.add_node(
        "approval",
        nodes.approval_node,
    )

    builder.add_node(
        "executor",
        nodes.executor_node,
    )

    builder.add_node(
        "git",
        nodes.git_node,
    )

    builder.add_edge(
        START,
        "retrieval",
    )


    builder.add_conditional_edges(
        "retrieval",
        retrieval_router,
        {
            "planner": "planner",
            "retrieval": "retrieval",
        },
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

    builder.add_conditional_edges(
        "git",
        git_router,
        {
            "planner": "planner",
            "end": END,
        },
    )

    return builder.compile(
        checkpointer=checkpointer
    )