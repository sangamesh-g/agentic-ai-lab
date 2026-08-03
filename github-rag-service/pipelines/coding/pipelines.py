from uuid import uuid4

from langgraph.types import Command

from pipelines.coding.graph import build_graph
from pipelines.coding.nodes import CodingNodes
from pipelines.coding.state import CodingGraphState

from slugify import slugify


class CodingPipeline:

    def __init__(
        self,
        nodes: CodingNodes,
        checkpointer,
    ):

        self.graph = build_graph(
            nodes,
            checkpointer,
        )

    async def run(
        self,
        *,
        goal: str,
        repository_id: int,
    ):

        thread_id = str(uuid4())

        state: CodingGraphState = {

            "thread_id": thread_id,

            "goal": goal,

            "repository_id": repository_id,

            "feature_branch": f"agent/{slugify(goal)}-{thread_id[:8]}",

            "context": None,

            "tasks": [],

            "history": [],

            "current_task": None,

            "retrival_response": None,

            "planner_response": None,

            "coding_response": None,

            "execution_result": None,

            "git_result": None,

            "approval": None,

            "comment": None,

            "filesystem_requests": [],

            "file_errors": None,

            "completed": False,

        }

        result = await self.graph.ainvoke(

            state,

            config={

                "configurable": {

                    "thread_id": thread_id,

                }

            },

        )

        return {

            "thread_id": thread_id,

            "result": result,

        }

    async def review(

        self,

        *,

        thread_id: str,

        decision,

    ):

        return await self.graph.ainvoke(

            Command(

                resume=decision.model_dump(),

            ),

            config={

                "configurable": {

                    "thread_id": thread_id,

                }

            },

        )