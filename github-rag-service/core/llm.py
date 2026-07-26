import logging
from core.logging import error_summary
from langchain_openai import ChatOpenAI
from core.state import state
from core.config import settings

from utils.measure import measure_time
logger = logging.getLogger(__name__)

from typing import TypeVar
from pydantic import BaseModel

from collections.abc import AsyncIterator
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    BaseMessage,
)

T = TypeVar("T", bound=BaseModel)

class LLMService:

    def __init__(self):

        self.provider = settings.llm_provider

        self.model = settings.llm_model

        self.client = ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            timeout=settings.llm_timeout,
        )

        logger.info(
            "Initialized LLM provider=%s model=%s",
            self.provider,
            self.model,
        )

    @measure_time("LLMService.generate")
    async def generate(
        self,
        *,
        messages: list[BaseMessage],
        temperature: float = 0.0,
        max_tokens: int = 8000,
        stream: bool = False,
        timeout: float | None = None,
        response_model: type[T] | None = None,
        **kwargs,
    ) -> str | AsyncIterator[str] | T:

        if stream and response_model is not None:
            raise ValueError(
                "Streaming is not supported with structured output."
            )

        if settings.fake_llm:

            response = await state.cache.get_fake_llm(
                messages,
                self.model,
            )

            if response:

                if response_model is not None:
                    return response_model.model_validate_json(response)

                return response

            logger.warning(
                "Fake LLM response not found in cache."
            )

        response = await state.cache.get_llm(
            messages,
            self.model,
        )

        if response:

            if response_model is not None:
                return response_model.model_validate_json(response)

            return response

        try:

            if stream:

                return self._stream(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=timeout,
                    **kwargs,
                )

            response = await self._generate(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
                response_model=response_model,
                **kwargs,
            )

            #
            # Structured output
            #
            if response_model is not None:

                await state.cache.set_llm(
                    messages,
                    self.model,
                    response.model_dump_json(),
                )

                return response

            #
            # Normal output
            #
            await state.cache.set_llm(
                messages,
                self.model,
                response.content,
            )

            return response.content

        except Exception as exc:

            logger.exception(
                "LLM generation failed "
                "(provider=%s, model=%s, error=%s)",
                self.provider,
                self.model,
                error_summary(exc),
            )

            raise

    async def generate_with_prompt(
        self,
        *,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 2048,
        stream: bool = False,
        timeout: float | None = None,
        response_model: type[T] | None = None,
        **kwargs,
    ) -> str | AsyncIterator[str] | T:
        """
        Convenience wrapper for simple prompt-based usage.
        """

        messages: list[BaseMessage] = []

        if system_prompt:
            messages.append(
                SystemMessage(
                    content=system_prompt,
                )
            )

        messages.append(
            HumanMessage(
                content=prompt,
            )
        )

        return await self.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            timeout=timeout,
            response_model=response_model,
            **kwargs,
        )

    async def _generate(
        self,
        messages: list[BaseMessage],
        temperature: float,
        max_tokens: int,
        timeout: float | None = None,
        response_model: type[T] | None = None,
        **kwargs,
    )-> AIMessage | T:

        llm = self.client.bind(
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            **kwargs,
        )

        if response_model is not None:
            llm = llm.with_structured_output(
                response_model,
            )

        return await llm.ainvoke(
            messages,
        )

    async def _stream(
        self,
        messages: list[BaseMessage],
        temperature: float,
        max_tokens: int,
        timeout: float | None = None,
        **kwargs,
    ) -> AsyncIterator[str]:

        llm = self.client.bind(
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            **kwargs,
        )

        async for chunk in llm.astream(messages):

            if chunk.content:
                yield str(chunk.content)
