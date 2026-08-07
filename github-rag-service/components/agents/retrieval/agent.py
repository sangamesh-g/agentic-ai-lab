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


from core.opik import opik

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

        trace = opik.trace(
            name="RetrievalAgent",
            input={
                "question": question,
                "repository_id": repository_id,
                "top_k": top_k,
                "max_iterations": max_iterations,
            },
        )

        try:

            state = RetrievalAgentState(
                question=question,
                repository_id=repository_id,
                top_k=top_k,
                max_iterations=max_iterations,
            )

            retrieval_request = RetrievalRequest(
                query=question,
                repository_id=repository_id,
                top_k=top_k,
            )

            #
            # Initial retrieval
            #
            retrieval_span = trace.span(
                name="Initial Retrieval",
                input=retrieval_request.model_dump(),
            )
            try:

                retrieval = await self._retrieval.retrieve(
                    retrieval_request
                )

                retrieval_span.update(
                    output={
                        "chunks": len(retrieval.context.chunks),
                    },
                    metadata={
                        "status": "success",
                    },
                )

            except Exception as exc:

                retrieval_span.update(
                    metadata={
                        "status": "error",
                        "error": str(exc),
                        "type": type(exc).__name__,
                    },
                )
                raise

            finally:
                retrieval_span.end()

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

            llm = self._llm.client.bind_tools(
                tools,
            )

            messages = build_prompt(
                question=state.question,
                existing_context=state.accumulated_context,
                iteration=1,
                max_iterations=state.max_iterations,
            )

            response: RetrievalAgentResponse | None = None

            while state.iteration < state.max_iterations:

                state.iteration += 1

                llm_span = trace.span(
                    name=f"LLM Iteration {state.iteration}",
                    input={
                        "messages": [
                            m.model_dump()
                            for m in messages
                        ],
                    },
                )

                try:

                    ai: AIMessage = await llm.ainvoke(
                        messages,
                    )

                    llm_span.update(
                        output=ai.model_dump(),
                        metadata={
                            "tool_calls": len(ai.tool_calls),
                            "finish_reason": ai.response_metadata.get(
                                "finish_reason",
                            ),
                            "usage": ai.usage_metadata,
                            "status": "success",
                        },
                    )

                except Exception as exc:

                    llm_span.update(
                        metadata={
                            "status": "error",
                            "error": str(exc),
                            "type": type(exc).__name__,
                        },
                    )
                    raise


                finally:
                    llm_span.end()

                logger.info(
                    "Iteration %d | tool_calls=%s",
                    state.iteration,
                    bool(ai.tool_calls),
                )

                messages.append(ai)

                #
                # Finished
                #
                if not ai.tool_calls:

                    response = RetrievalAgentResponse(
                        answer=ai.content or "",
                        context=state.accumulated_context,
                        iteration=state.iteration,
                    )

                    break

                #
                # Execute tools
                #
                for tool_call in ai.tool_calls:

                    tool = tool_map[
                        tool_call["name"]
                    ]

                    tool_span = trace.span(
                        name=f"Tool:{tool.name}",
                        input=tool_call["args"],
                    )

                    try:

                        result = await tool.ainvoke(
                            tool_call["args"],
                        )

                        tool_span.update(
                            output=result,
                            metadata={
                                "status": "success",
                            },
                        )

                    except Exception as exc:

                        tool_span.update(
                            metadata={
                                "status": "error",
                                "error": str(exc),
                                "type": type(exc).__name__,
                            },
                        )
                        raise

                    finally:
                        tool_span.end()

                    if (
                        isinstance(result, list)
                        and result
                        and isinstance(result[0], SearchResult)
                    ):

                        expand_span = trace.span(
                            name="Context Expansion",
                            input={
                                "search_results": len(result),
                            },
                        )

                        try:

                            expanded = await self._context_expander.expand(result)

                            targeted_context = self._context_builder.build(expanded)

                            expand_span.update(
                                output={
                                    "chunks": len(targeted_context.chunks),
                                },
                                metadata={
                                    "status": "success",
                                },
                            )

                        except Exception as exc:

                            expand_span.update(
                                metadata={
                                    "status": "error",
                                    "error": str(exc),
                                    "type": type(exc).__name__,
                                },
                            )
                            raise

                        finally:
                            expand_span.end()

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

            if response is None:

                logger.warning(
                    "Maximum retrieval iterations reached."
                )

                response = RetrievalAgentResponse(
                    answer="Unable to answer within the maximum retrieval iterations.",
                    context=state.accumulated_context,
                    iteration=state.iteration,
                )

            trace.update(
                output={
                    "answer": response.answer,
                    "iterations": response.iteration,
                    "context_chunks": len(
                        response.context.chunks,
                    ),
                }
            )

            trace.update(
                output=response.model_dump(),
                metadata={
                    "status": "success",
                    "iterations": state.iteration,
                    "context_chunks": len(response.context.chunks),
                },
            )

            trace.end()

            return response

        except Exception as exc:

            trace.update(
                metadata={
                    "status": "error",
                    "error": str(exc),
                    "type": type(exc).__name__,
                    "iteration": state.iteration,
                },
            )
            trace.end()

            raise