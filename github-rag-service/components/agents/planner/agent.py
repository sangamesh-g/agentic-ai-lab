import json

from pathlib import Path
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from components.agents.base import BaseAgent
from components.agents.planner.prompts import PROMPT
from components.agents.planner.schemas import (
    PlannerRequest,
    PlannerResponse,
)
from components.tools.code.read_symbols import create_read_symbols_tool
from components.tools.filesystem.tool import create_filesystem_tools
from components.tools.retrieval.chunk import create_chunk_retrieval_tool
from components.tools.retrieval.symbol import create_symbol_retrieval_tool
from core.llm import LLMService
from sqlalchemy.ext.asyncio import AsyncSession
from domain.parsing.service import CodeParserService
from domain.tree.service import RepositoryTreeService
import logging

logger = logging.getLogger(__name__)

MAX_LLM_CALLS = 4
MAX_TOOL_ITERATIONS = MAX_LLM_CALLS - 1

class PlannerAgent(BaseAgent):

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
        self._chunk_tool = create_chunk_retrieval_tool(db)
        self._symbol_tool = create_symbol_retrieval_tool(db)
        self._read_symbols_tool = create_read_symbols_tool(parser, Path(clone_path))

    async def run(
        self,
        request: PlannerRequest,
    ) -> PlannerResponse:

        tree = await self._tree_service.get_tree(
            clone_path=self._clone_path,
        )


        tools = [
            *self._filesystem_tools,
            # self._chunk_tool,
            # self._symbol_tool,
            self._read_symbols_tool,
        ]

        tool_map = {
            tool.name: tool
            for tool in tools
        }

        llm = self._llm.client.bind_tools(tools)

        messages = PROMPT.format_messages(
            goal=request.goal,
            context=request.context.model_dump_json(indent=2),
            tasks=json.dumps(
                [task.model_dump() for task in request.tasks],
                indent=2,
            ),
            history=json.dumps(
                [i.model_dump() for i in request.history],
                indent=2,
            )
            if request.history
            else "No previous planning iterations.",
            repository_tree=(
                tree.tree_text
                if tree is not None
                else "Repository tree is not available. Use the filesystem tools."
            ),
            tool_iteration=1,
            max_tool_iterations=MAX_TOOL_ITERATIONS,
            iteration_instruction=(
                "You may use tools or return final PlannerResponse JSON."
            ),
        )

        for attempt in range(MAX_LLM_CALLS):

            # Reserve the final attempt for a response without tool bindings.
            # This guarantees a bounded agent loop even when the model keeps
            # requesting the same tool.
            active_llm = (
                llm
                if attempt < MAX_LLM_CALLS - 1
                else self._llm.client
            )

            ai: AIMessage = await active_llm.ainvoke(messages)

            messages.append(ai)

            if not ai.tool_calls:
                try:
                    return PlannerResponse.model_validate_json(
                        self._llm.extract_text(ai),
                    )

                except Exception:
                    logger.exception(
                        "Planner returned invalid structured response: %r",
                        ai.content,
                    )
                    raise

            if attempt == MAX_LLM_CALLS - 1:
                raise RuntimeError(
                    "Planner exceeded its tool-call budget without returning "
                    "a final PlannerResponse."
                )

            for tool_call in ai.tool_calls:
                tool = tool_map.get(tool_call["name"])

                if tool is None:
                    messages.append(
                        ToolMessage(
                            tool_call_id=tool_call["id"],
                            content=f"Unknown tool: {tool_call['name']}.",
                        )
                    )
                    continue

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

            if attempt == MAX_LLM_CALLS - 2:
                messages.append(
                    HumanMessage(
                        content=(
                            f"Tool-call iteration {MAX_TOOL_ITERATIONS} of "
                            f"{MAX_TOOL_ITERATIONS}: this is the final turn "
                            "that can use tools. Make all remaining necessary "
                            "tool calls now, or return PlannerResponse JSON if "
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
                            "multiple tool calls or return PlannerResponse JSON if no "
                            "more evidence is required."
                        ),
                    )
                )

        raise RuntimeError("Planner exhausted its LLM-call budget.")
