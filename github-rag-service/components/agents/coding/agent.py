import json

from components.agents.base import BaseAgent
from components.agents.coding.prompts import PROMPT
from components.agents.coding.schemas import (
    CodingRequest,
    CodingResponse,
)
from core.llm import LLMService


class CodingAgent(BaseAgent):

    def __init__(
        self,
        llm: LLMService,
    ):
        self._llm = llm

    async def run(
        self,
        request: CodingRequest,
    ) -> CodingResponse:

        messages = PROMPT.format_messages(

            goal=request.goal,

            task=json.dumps(
                request.task.model_dump(),
                indent=2,
            ),

            context=request.context.model_dump_json(
                indent=2,
            ),

        )

        return await self._llm.generate(

            messages=messages,

            response_model=CodingResponse,

            temperature=0.0,

        )