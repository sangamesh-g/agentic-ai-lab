import json

from components.agents.base import BaseAgent
from components.agents.planner.prompts import PROMPT
from components.agents.planner.schemas import (
    PlannerRequest,
    PlannerResponse,
)
from core.llm import LLMService


class PlannerAgent(BaseAgent):

    def __init__(
        self,
        llm: LLMService,
    ):
        self._llm = llm

    async def run(
        self,
        request: PlannerRequest,
    ) -> PlannerResponse:

        messages = PROMPT.format_messages(

            goal=request.goal,

            context=request.context.model_dump_json(
                indent=2,
            ),

            tasks=json.dumps(
                [
                    task.model_dump()
                    for task in request.tasks
                ],
                indent=2,
            ),

            last_result=request.last_result
            or "No previous task.",

        )

        return await self._llm.generate(

            messages=messages,

            response_model=PlannerResponse,

            temperature=0.0,

        )