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
    RetrievalResponse,
    RetrievedContext,
)
from components.utils.context import merge_contexts
from components.retrieval.service import RetrievalService
from components.tools.retrieval import TargetedRetrievalTool
from core.llm import LLMService

logger = logging.getLogger(__name__)


class RetrievalAgent(BaseAgent):

    def __init__(
        self,
        retrieval_service: RetrievalService,
        targeted_tool: TargetedRetrievalTool,
        llm: LLMService,
    ):
        self._retrieval = retrieval_service
        self._tool = targeted_tool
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

            logger.info("retrieval_request: %s", decision.retrieval_request)

            retrieval = await self._tool.execute(
                decision.retrieval_request,
            )

            logger.info("retrieval.context: %s", retrieval)
            logger.info("accumulated_context: %s", agent_state.accumulated_context)

            agent_state.accumulated_context = merge_contexts(
                agent_state.accumulated_context,
                retrieval.context,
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

        return "Unable to answer."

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