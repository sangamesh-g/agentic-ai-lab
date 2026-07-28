import asyncio
import logging

from components.agents.base import BaseAgent
from components.agents.retrieval.prompts import build_prompt
from components.agents.retrieval.schemas import (
    RetrievalAgentState,
    RetrievalAttempt,
    RetrievalDecision,
    RetrievalAgentResponse,
)
from components.retrieval.schemas import (
    RetrievalRequest,
    RetrievedContext,
)
from components.utils.context import merge_contexts
from components.retrieval.service import RetrievalService
from components.context.builder import ContextBuilder
from components.context.expander import ContextExpander
from components.tools.retrieval.chunk import create_chunk_retrieval_tool
from components.tools.retrieval.symbol import create_symbol_retrieval_tool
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
        self._context_expander = ContextExpander(db)
        self._context_builder = ContextBuilder()
        self._llm = llm

    async def run(
        self,
        *,
        question: str,
        repository_id: int,
        top_k: int = 10,
        max_iterations: int = 2,
    ) -> str:

        agent_state = RetrievalAgentState(

            original_question=question,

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

        agent_state.accumulated_context = retrieval.context

        while agent_state.iteration < agent_state.max_iterations:

            agent_state.iteration += 1

            decision = await self._decide(

                question=agent_state.original_question,

                existing_context=agent_state.accumulated_context,

                iteration=agent_state.iteration,

                max_iterations=agent_state.max_iterations,

            )

            agent_state.attempts.append(

                RetrievalAttempt(

                    iteration=agent_state.iteration,

                    query=question,

                    retrieval=retrieval,

                    decision=decision,

                )

            )

            if decision.decision == "complete":

                agent_state.final_answer = decision.answer

                return RetrievalAgentResponse(
                    answer=decision.answer,
                    context=agent_state.accumulated_context,
                    iteration=agent_state.iteration,
                )

            if decision.retrieval_request is None:

                raise RuntimeError(
                    "LLM requested retry without retrieval_request."
                )

            # logger.info("retrieval_request: %s", decision.retrieval_request)

            request = decision.retrieval_request

            chunk_results, symbol_results = await asyncio.gather(
                self._chunk_tool.ainvoke(
                    {
                        "repository_id": request.repository_id,
                        "chunks": request.chunks,
                    }
                ),
                self._symbol_tool.ainvoke(
                    {
                        "repository_id": request.repository_id,
                        "symbols": request.symbols,
                    }
                ),
            )

            results = chunk_results + symbol_results

            expanded_results = await self._context_expander.expand(
                results,
            )

            targeted_context = self._context_builder.build(
                expanded_results,
            )

            agent_state.accumulated_context = merge_contexts(
                agent_state.accumulated_context,
                targeted_context,
            )

        logger.warning(
            "Maximum retrieval iterations reached."
        )

        if agent_state.attempts:
            return RetrievalAgentResponse(
                answer=agent_state.attempts[-1].decision.answer or "Unable to answer confidently (or) Error Occured.",
                context=agent_state.accumulated_context,
                iteration=agent_state.iteration,
            )

        return RetrievalAgentResponse(answer="Unable to answer.",context=agent_state.accumulated_context, iteration=agent_state.iteration)

    async def _decide(
        self,
        *,
        question: str,
        existing_context: RetrievedContext,
        iteration: int,
        max_iterations: int,
    ) -> RetrievalDecision:

        messages = build_prompt(

            question=question,

            iteration=iteration,

            max_iterations=max_iterations,

            existing_context=existing_context,

        )

        return await self._llm.generate(

            messages=messages,

            response_model=RetrievalDecision,

            temperature=0.0,

        )