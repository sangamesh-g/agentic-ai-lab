import json
import logging

from langchain_core.messages import AIMessage, ToolMessage

from components.agents.base import BaseAgent
from components.agents.retrieval.prompts import build_prompt
from components.agents.retrieval.schemas import (
    RetrievalAgentResponse,
    RetrievalAgentState,
)
from components.context.builder import ContextBuilder
from components.context.expander import ContextExpander
from components.retrieval.schemas import RetrievalRequest, SearchResult
from components.retrieval.service import RetrievalService
from components.tools.context.context_manager import create_context_manager_tool
from components.tools.retrieval.chunk import create_chunk_retrieval_tool
from components.tools.retrieval.symbol import create_symbol_retrieval_tool

from components.utils.context import merge_contexts
from core.llm import LLMService
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class RetrievalAgent(BaseAgent):

    def __init__(
        self,
        db: AsyncSession,
        retrieval_service: RetrievalService,
        llm: LLMService,
    ):
        self._retrieval = retrieval_service

        self._chunk_tool = create_chunk_retrieval_tool(db)
        self._symbol_tool = create_symbol_retrieval_tool(db)

        self._context_builder = ContextBuilder()
        self._context_expander = ContextExpander(db)

        self._llm = llm

    async def run(
        self,
        *,
        question: str,
        repository_id: int,
        top_k: int = 10,
        max_iterations: int = 2,
    ) -> RetrievalAgentResponse:

        state = RetrievalAgentState(
            question=question,
            repository_id=repository_id,
            top_k=top_k,
            max_iterations=max_iterations,
        )

        retrieval = await self._retrieval.retrieve(
            RetrievalRequest(
                query=question,
                repository_id=repository_id,
                top_k=top_k,
            )
        )

        state.accumulated_context = retrieval.context

        context_tool = create_context_manager_tool(
            state.accumulated_context,
        )

        tools = [
            self._chunk_tool,
            self._symbol_tool,
            context_tool,
        ]

        tool_map = {
            tool.name: tool
            for tool in tools
        }

        llm = self._llm.client.bind_tools(tools)

        messages = build_prompt(
            question=state.question,
            existing_context=state.accumulated_context,
            iteration=1,
            max_iterations=state.max_iterations,
        )

        while state.iteration <= state.max_iterations:

            state.iteration += 1

            ai: AIMessage = await llm.ainvoke(messages)

            logger.info(
                "Iteration %d | content=%r tool_calls=%s",
                state.iteration,
                ai.content,
                bool(ai.tool_calls),
            )

            messages.append(ai)

            if not ai.tool_calls:

                return RetrievalAgentResponse(
                    answer=ai.content or "",
                    context=state.accumulated_context,
                    iteration=state.iteration,
                )

            for tool_call in ai.tool_calls:

                tool = tool_map[tool_call["name"]]

                result = await tool.ainvoke(
                    tool_call["args"],
                )

                if (
                    isinstance(result, list)
                    and result
                    and isinstance(result[0], SearchResult)
                ):

                    expanded = await self._context_expander.expand(
                        result,
                    )

                    targeted_context = self._context_builder.build(
                        expanded,
                    )

                    state.accumulated_context = merge_contexts(
                        state.accumulated_context,
                        targeted_context,
                    )

                    tool_result = targeted_context.model_dump()

                else:

                    tool_result = result

                messages.append(
                    ToolMessage(
                        tool_call_id=tool_call["id"],
                        content=json.dumps(
                            tool_result,
                            default=str,
                        ),
                    )
                )

        logger.warning(
            "Maximum retrieval iterations reached."
        )

        return RetrievalAgentResponse(
            answer="Unable to answer within the maximum retrieval iterations.",
            context=state.accumulated_context,
            iteration=state.iteration,
        )