import json

from langchain_core.messages import AIMessage, ToolMessage

from components.agents.base import BaseAgent
from components.agents.coding.prompts import PROMPT
from components.agents.coding.schemas import (
    CodingRequest,
    CodingResponse,
)
from components.tools.code.read_symbols import create_read_symbols_tool
from components.tools.context.context_manager import create_context_manager_tool
from components.tools.filesystem.tool import FilesystemTool
from components.tools.retrieval.chunk import create_chunk_retrieval_tool
from components.tools.retrieval.symbol import create_symbol_retrieval_tool
from core.llm import LLMService
from sqlalchemy.ext.asyncio import AsyncSession
from domain.parsing.parsers.editing.base import BaseCodeParser


class CodingAgent(BaseAgent):

    def __init__(
        self,
        db: AsyncSession,
        parser: BaseCodeParser,
        llm: LLMService,
    ):
        self._llm = llm

        filesystem = FilesystemTool()

        self._read_file_tool = filesystem.read_file
        self._chunk_tool = create_chunk_retrieval_tool(db)
        self._symbol_tool = create_symbol_retrieval_tool(db)
        self._read_symbols_tool = create_read_symbols_tool(parser)

    async def run(
        self,
        request: CodingRequest,
    ) -> CodingResponse:

        context_tool = create_context_manager_tool(
            request.context,
        )

        tools = [
            self._read_file_tool,
            self._chunk_tool,
            self._symbol_tool,
            self._read_symbols_tool,
            context_tool,
        ]

        tool_map = {
            tool.name: tool
            for tool in tools
        }

        llm = self._llm.client.bind_tools(tools)

        messages = PROMPT.format_messages(
            goal=request.goal,
            task=json.dumps(
                request.task.model_dump(),
                indent=2,
            ),
            context=request.context.model_dump_json(indent=2),
            )

        while True:

            ai: AIMessage = await llm.ainvoke(messages)

            messages.append(ai)

            if not ai.tool_calls:
                return CodingResponse.model_validate_json(
                    ai.content,
                )

            for tool_call in ai.tool_calls:

                tool = tool_map[tool_call["name"]]

                result = await tool.ainvoke(
                    tool_call["args"],
                )

                messages.append(
                    ToolMessage(
                        tool_call_id=tool_call["id"],
                        content=json.dumps(
                            result,
                            default=str,
                        ),
                    )
                )