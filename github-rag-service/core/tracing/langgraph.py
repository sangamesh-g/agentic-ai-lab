from opik.integrations.langchain import (
    OpikTracer,
    track_langgraph,
)

from core.config import settings
from core.opik import opik

def instrument_langgraph(graph):
    """
    Instrument a compiled LangGraph workflow with Opik.

    The returned graph is safe to use normally:

        await graph.ainvoke(...)

    Opik automatically records the graph execution,
    nodes, nested LangChain calls, and tool executions.
    """

    if not settings.enable_tracing:
        return graph

    tracer = OpikTracer(
        project_name=settings.opik_project_name,
        tags=[
            "github-rag",
            "agentic-workflow",
        ],
        metadata={
            "service": "github-rag-service",
            "environment": settings.environment,
        },
        graph=graph.get_graph(xray=True),
    )

    return track_langgraph(
        graph,
        tracer,
    )