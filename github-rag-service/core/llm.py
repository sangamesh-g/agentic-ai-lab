import logging
from collections.abc import AsyncIterator
from core.logging import error_summary
from openai import AsyncOpenAI
from core.state import state
from core.config import settings

from utils.measure import measure_time
logger = logging.getLogger(__name__)

import json
from typing import TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

class LLMService:

    def __init__(self):

        self.provider = settings.llm_provider

        self.model = settings.llm_model

        self.client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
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
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 2048,
        stream: bool = False,
        timeout: float | None = None,
        response_model: type[T] | None = None,
        **kwargs,
    ) -> str | AsyncIterator[str] | T:

        if settings.fake_llm:

            response = await state.cache.get_fake_llm(
                messages,
                self._model,
            )

            if response is not None:
                return response

            else:
                logger.warning(
                    "Fake LLM response not found in cache for messages: %s",
                    messages,
                )

                return json.dumps(
                    messages,
                    indent=2,
                    ensure_ascii=False,
                )

        response = await state.cache.get_llm(
            messages,
            self._model,
        )

        if response is not None:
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

            if response_model is not None:

                response= await self._generate_with_model(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=timeout,
                    response_model=response_model,
                    **kwargs,
                )

            else:
                response = await self._generate(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=timeout,
                    **kwargs,
                )

            await state.cache.set_llm(
                messages,
                self._model,
                response,
            )

            return response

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
        **kwargs,
    ) -> str | AsyncIterator[str]:
        """
        Convenience wrapper for simple prompt-based usage.
        """

        messages: list[dict[str, str]] = []

        if system_prompt:

            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        return await self.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            timeout=timeout,
            **kwargs,
        )

    async def _generate(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        timeout: float | None = None,
        **kwargs,
    ) -> str:

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            **kwargs,
        )

        return response.choices[0].message.content or ""

    async def _generate_with_model(
            self,
            messages: list[dict[str, str]],
            temperature: float,
            max_tokens: int,
            timeout: float | None = None,
            response_model: type[T] | None = None,
            **kwargs,
    ) -> str | T:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            **kwargs,
        )

        content = response.choices[0].message.content or ""

        if response_model is not None:

            try:

                return response_model.model_validate_json(content)

            except Exception as exc:

                logger.exception(
                    "Failed to parse LLM response into model %s: %s",
                    response_model.__name__,
                    error_summary(exc),
                )

                raise

        return content

    async def _stream(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        timeout: float | None = None,
        **kwargs,
    ) -> AsyncIterator[str]:

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
            timeout=timeout,
            **kwargs,
        )

        async for chunk in stream:

            delta = chunk.choices[0].delta.content

            if delta:

                yield delta

    async def close(self):

        await self.client.close()