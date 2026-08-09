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


from core.state import state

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
        max_iterations: int = 5,
    ) -> RetrievalAgentResponse:

        trace = state.tracing.start_trace(
            name="RetrievalAgent",
            input={
                "question": question,
                "repository_id": repository_id,
                "top_k": top_k,
                "max_iterations": max_iterations,
            },
        )

        retriever_state: RetrievalAgentState | None = None

        try:

            retriever_state = RetrievalAgentState(
                question=question,
                repository_id=repository_id,
                top_k=top_k,
                max_iterations=max_iterations,
            )

            # ============================================================
            # Initial Retrieval
            # ============================================================

            retrieval_request = RetrievalRequest(
                query=question,
                repository_id=repository_id,
                top_k=top_k,
            )

            retrieval_span = state.tracing.start_span(
                trace,
                name="Initial Retrieval",
                input=retrieval_request.model_dump(),
            )

            try:

                retrieval = await self._retrieval.retrieve(
                    retrieval_request
                )

                state.tracing.end_span(
                    retrieval_span,
                    output={
                        "chunks": len(
                            retrieval.context.chunks
                        ),
                    },
                    metadata={
                        "status": "success",
                    },
                )

            except Exception as exc:

                state.tracing.end_span(
                    retrieval_span,
                    metadata={
                        "status": "error",
                    },
                    error=exc,
                )

                raise

            retriever_state.accumulated_context = (
                retrieval.context
            )

            # ============================================================
            # Tools
            # ============================================================

            context_tool = (
                create_context_manager_tool(
                    retriever_state.accumulated_context,
                )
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

            # IMPORTANT:
            #
            # The agent does not access:
            #
            #     self._llm.client
            #
            # LLMService owns provider-specific model handling.

            llm = self._llm.bind_tools(
                tools,
            )

            # ============================================================
            # Initial Prompt
            # ============================================================

            messages = build_prompt(
                question=retriever_state.question,
                existing_context=(
                    retriever_state.accumulated_context
                ),
                iteration=1,
                max_iterations=(
                    retriever_state.max_iterations
                ),
            )

            response: RetrievalAgentResponse | None = None

            # ============================================================
            # Retrieval / LLM Loop
            # ============================================================

            while (
                retriever_state.iteration
                < retriever_state.max_iterations
            ):

                retriever_state.iteration += 1

                # --------------------------------------------------------
                # LLM
                # --------------------------------------------------------

                llm_span = state.tracing.start_span(
                    trace,
                    name=(
                        f"LLM Iteration "
                        f"{retriever_state.iteration}"
                    ),
                    input={
                        "iteration": retriever_state.iteration,
                        "messages": [
                            message.model_dump()
                            for message in messages
                        ],
                    },
                )

                try:

                    ai: AIMessage = (
                        await llm.ainvoke(
                            messages,
                        )
                    )

                    # Provider-independent textual output.
                    extracted_text = (
                        self._llm.extract_text(ai)
                    )

                    state.tracing.end_span(
                        llm_span,
                        output={
                            "content": extracted_text,
                            "tool_calls": (
                                ai.tool_calls
                            ),
                            "response": (
                                ai.model_dump()
                            ),
                        },
                        metadata={
                            "status": "success",
                            "tool_call_count": len(
                                ai.tool_calls
                            ),
                            "finish_reason": (
                                ai.response_metadata.get(
                                    "finish_reason"
                                )
                            ),
                            "usage": ai.usage_metadata,
                            "model": ai.response_metadata.get(
                                "model_name"
                            ),
                        },
                    )

                except Exception as exc:

                    state.tracing.end_span(
                        llm_span,
                        error=exc,
                        metadata={
                            "iteration": (
                                retriever_state.iteration
                            ),
                        },
                    )

                    raise

                logger.info(
                    "Iteration %d | tool_calls=%s",
                    retriever_state.iteration,
                    bool(ai.tool_calls),
                )

                # --------------------------------------------------------
                # VERY IMPORTANT:
                #
                # Always append the AIMessage before ToolMessages.
                #
                # Provider-independent LangChain tool-call protocol:
                #
                # AIMessage
                #      ↓
                # ToolMessage
                #      ↓
                # AIMessage
                # --------------------------------------------------------

                messages.append(ai)

                # --------------------------------------------------------
                # Final Answer
                # --------------------------------------------------------

                if not ai.tool_calls:

                    response = RetrievalAgentResponse(
                        answer=extracted_text,
                        context=(
                            retriever_state.accumulated_context
                        ),
                        iteration=(
                            retriever_state.iteration
                        ),
                    )

                    break

                # --------------------------------------------------------
                # Tool Execution
                # --------------------------------------------------------

                for tool_call in ai.tool_calls:

                    tool_name = tool_call["name"]

                    tool = tool_map.get(
                        tool_name
                    )

                    if tool is None:

                        raise RuntimeError(
                            f"Unknown tool requested by LLM: "
                            f"{tool_name}"
                        )

                    tool_args = tool_call.get(
                        "args",
                        {},
                    )

                    tool_span = state.tracing.start_span(
                        trace,
                        name=f"Tool:{tool_name}",
                        input={
                            "tool_name": tool_name,
                            "arguments": tool_args,
                            "tool_call_id": (
                                tool_call["id"]
                            ),
                        },
                    )

                    try:

                        result = await tool.ainvoke(
                            tool_args,
                        )

                        state.tracing.end_span(
                            tool_span,
                            output={
                                "result": result,
                            },
                            metadata={
                                "status": "success",
                            },
                        )

                    except Exception as exc:

                        state.tracing.end_span(
                            tool_span,
                            error=exc,
                            metadata={
                                "tool_name": tool_name,
                                "tool_call_id": (
                                    tool_call["id"]
                                ),
                            },
                        )

                        raise

                    # ----------------------------------------------------
                    # Context Expansion
                    # ----------------------------------------------------

                    if (
                        isinstance(result, list)
                        and result
                        and isinstance(
                            result[0],
                            SearchResult,
                        )
                    ):

                        expansion_span = (
                            state.tracing.start_span(
                                trace,
                                name="Context Expansion",
                                input={
                                    "search_results": len(
                                        result
                                    ),
                                    "tool_name": tool_name,
                                },
                            )
                        )

                        try:

                            expanded = (
                                await self._context_expander.expand(
                                    result
                                )
                            )

                            targeted_context = (
                                self._context_builder.build(
                                    expanded
                                )
                            )

                            state.tracing.end_span(
                                expansion_span,
                                output={
                                    "expanded_results": len(
                                        expanded
                                    ),
                                    "chunks": len(
                                        targeted_context.chunks
                                    ),
                                },
                                metadata={
                                    "status": "success",
                                },
                            )

                        except Exception as exc:

                            state.tracing.end_span(
                                expansion_span,
                                error=exc,
                            )

                            raise

                        # ------------------------------------------------
                        # Merge Context
                        # ------------------------------------------------

                        retriever_state.accumulated_context = (
                            merge_contexts(
                                retriever_state.accumulated_context,
                                targeted_context,
                            )
                        )

                        tool_result = (
                            targeted_context.model_dump()
                        )

                    else:

                        tool_result = result

                    # ----------------------------------------------------
                    # Tool Message
                    # ----------------------------------------------------

                    messages.append(
                        ToolMessage(
                            tool_call_id=tool_call["id"],
                            content=json.dumps(
                                tool_result,
                                default=str,
                            ),
                        )
                    )

            # ============================================================
            # Maximum Iterations
            # ============================================================

            if response is None:

                logger.warning(
                    "Maximum retrieval iterations reached."
                )

                response = RetrievalAgentResponse(
                    answer=(
                        "Unable to answer within the "
                        "maximum retrieval iterations."
                    ),
                    context=(
                        retriever_state.accumulated_context
                    ),
                    iteration=(
                        retriever_state.iteration
                    ),
                )

            # ============================================================
            # Successful Trace
            # ============================================================

            state.tracing.end_trace(
                trace,
                output={
                    "response": response.model_dump(),
                },
                metadata={
                    "status": "success",
                    "iterations": (
                        retriever_state.iteration
                    ),
                    "context_chunks": len(
                        response.context.chunks
                    ),
                },
            )

            return response

        except Exception as exc:

            # ============================================================
            # Failed Trace
            # ============================================================

            state.tracing.end_trace(
                trace,
                error=exc,
                metadata={
                    "iteration": (
                        retriever_state.iteration
                        if retriever_state is not None
                        else 0
                    ),
                },
            )

            raise