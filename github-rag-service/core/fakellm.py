import json
import logging
from collections.abc import AsyncIterator
from pathlib import Path
from typing import TypeVar

from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from core.llm import LLMService
from core.state import state

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class FakeLLM:
    def __init__(
        self,
        response_file: str
        | Path = "D:\\agentic-ai-lab\\github-rag-service\\logs\\response_model.jsonl",
    ):
        self._real_llm = LLMService()

        self.provider = self._real_llm.provider
        self.model = self._real_llm.model

        self.ainvoke = self._real_llm.ainvoke
        self.bind_tools = self._real_llm.bind_tools

        with open(response_file, "r", encoding="utf-8") as f:
            self._responses: dict[str, dict] = json.load(f)

    async def generate(
        self,
        *,
        messages: list[BaseMessage],
        temperature: float = 0.0,
        max_tokens: int | None = None,
        stream: bool = False,
        timeout: float | None = None,
        response_model: type[T] | None = None,
        **kwargs,
    ) -> str | AsyncIterator[str] | T:

        #
        # Fake responses only support structured output.
        #
        if response_model is not None:
            #
            # Cache
            #
            response = await state.cache.get_fake_llm(
                messages,
                self._real_llm.model,
            )

            if response is not None:
                return response_model.model_validate_json(response)

            #
            # Fixture
            #
            data = self._responses.get(
                response_model.__name__,
            )

            if data is not None:
                response = response_model.model_validate(data)

                await state.cache.set_fake_llm(
                    messages,
                    self._real_llm.model,
                    response.model_dump_json(),
                )

                return response

            logger.warning(
                "Fake response not found for %s. Falling back to real LLM.",
                response_model.__name__,
            )

        #
        # Delegate to real LLM
        #
        return await self._real_llm.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            timeout=timeout,
            response_model=response_model,
            **kwargs,
        )

    async def generate_with_prompt(
        self,
        *,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        stream: bool = False,
        timeout: float | None = None,
        response_model: type[T] | None = None,
        **kwargs,
    ) -> str | AsyncIterator[str] | T:

        return await self._real_llm.generate_with_prompt(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            timeout=timeout,
            response_model=response_model,
            **kwargs,
        )
