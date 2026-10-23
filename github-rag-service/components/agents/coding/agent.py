import json
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from components.agents.base import BaseAgent
from components.agents.coding.prompts import PROMPT
from components.agents.coding.schemas import CodingRequest, CodingResponse
from components.tools.code.read_symbols import create_read_symbols_tool
from components.tools.filesystem.tool import create_filesystem_tools
from core.llm import LLMService
from domain.parsing.service import CodeParserService
from domain.tree.service import RepositoryTreeService
from sqlalchemy.ext.asyncio import AsyncSession


MAX_LLM_CALLS = 4
MAX_TOOL_ITERATIONS = MAX_LLM_CALLS - 1


class CodingAgent(BaseAgent):
    def __init__(
        self,
        db: AsyncSession,
        parser: CodeParserService,
        llm: LLMService,
        clone_path: str,
    ):
        self._llm = llm
        self._clone_path = clone_path
        self._tree_service = RepositoryTreeService(db)

        self._filesystem_tools = create_filesystem_tools(
            Path(clone_path),
            readonly=True,
        )
        self._read_symbols_tool = create_read_symbols_tool(parser, Path(clone_path))

    async def run(
        self,
        request: CodingRequest,
    ) -> CodingResponse:
        tree = await self._tree_service.get_tree(
            clone_path=self._clone_path,
        )

        tools = [
            *self._filesystem_tools,
            self._read_symbols_tool,
        ]

        tool_map = {tool.name: tool for tool in tools}

        llm = self._llm.client.bind_tools(tools)

        messages = PROMPT.format_messages(
            goal=request.goal,
            task=request.task.model_dump_json(indent=2),
            context=request.context.model_dump_json(indent=2),
            repository_tree=(
                tree.tree_text
                if tree is not None
                else "Repository tree is not available. Use the filesystem tools."
            ),
            tool_iteration=1,
            max_tool_iterations=MAX_TOOL_ITERATIONS,
            iteration_instruction=(
                "You may use tools or return final CodingResponse JSON."
            ),
        )

        for attempt in range(MAX_LLM_CALLS):
            active_llm = (
                llm
                if attempt < MAX_LLM_CALLS - 1
                else self._llm.client
            )

            ai: AIMessage = await active_llm.ainvoke(messages)

            messages.append(ai)

            if not ai.tool_calls:
                return CodingResponse.model_validate_json(
                    self._llm.extract_text(ai),
                )

            if attempt == MAX_LLM_CALLS - 1:
                raise RuntimeError(
                    "Coding agent exceeded its tool-call budget without "
                    "returning a final CodingResponse."
                )

            for tool_call in ai.tool_calls:
                tool = tool_map.get(tool_call["name"])

                if tool is None:
                    # Append an error message if the tool is not found
                    messages.append(
                        ToolMessage(
                            tool_call_id=tool_call["id"],
                            content=f"Error: Tool '{tool_call['name']}' not found.",
                        )
                    )
                    continue

                result = await tool.ainvoke(tool_call["args"])

                messages.append(
                    ToolMessage(
                        tool_call_id=tool_call["id"],
                        content=json.dumps(result, default=str),
                    )
                )

            if attempt == MAX_LLM_CALLS - 2:
                messages.append(
                    HumanMessage(
                        content=(
                            f"Tool-call iteration {MAX_TOOL_ITERATIONS} of "
                            f"{MAX_TOOL_ITERATIONS}: this is the final turn "
                            "that can use tools. Make all remaining necessary "
                            "tool calls now, or return CodingResponse JSON if "
                            "you already have enough evidence. The next LLM "
                            "call is final-answer-only."
                        ),
                    )
                )
            elif attempt < MAX_LLM_CALLS - 2:
                messages.append(
                    HumanMessage(
                        content=(
                            f"Tool-call iteration {attempt + 2} of "
                            f"{MAX_TOOL_ITERATIONS}. You may batch independent "
                            "multiple tool calls or return CodingResponse JSON if no "
                            "more evidence is required."
                        ),
                    )
                )

        raise RuntimeError("Coding agent exhausted its LLM-call budget.")
