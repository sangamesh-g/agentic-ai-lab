import logging
from collections.abc import AsyncIterator
from core.logging import error_summary
from openai import AsyncOpenAI

from core.config import settings


logger = logging.getLogger(__name__)


class LLMService:

    def __init__(self):

        self.provider = settings.LLM_PROVIDER

        self.model = settings.LLM_MODEL

        self.client = AsyncOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
        )

        logger.info(
            "Initialized LLM provider=%s model=%s",
            self.provider,
            self.model,
        )

    async def generate(
        self,
        *,
        system_prompt: str | None = None,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,# only for output tokens
        stream: bool = False,
        timeout: float | None = None,
        **kwargs,
    ) -> str | AsyncIterator[str]:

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

        if stream:

            return self._stream(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
                **kwargs,
            )

        return await self._generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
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

        try:

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
                **kwargs,
            )

            return response.choices[0].message.content or ""

        except Exception:

            logger.exception(
                "LLM generation failed "
                "(provider=%s, model=%s, error=%s)",
                self.provider,
                self.model,
                error_summary(Exception),
            )

            raise

    async def _stream(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        timeout: float | None = None,
        **kwargs,
    ) -> AsyncIterator[str]:

        try:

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

        except Exception:

            logger.exception(
                "LLM streaming failed "
                "(provider=%s, model=%s, error=%s)",
                self.provider,
                self.model,
                error_summary(Exception),
            )

            raise

    async def close(self):

        await self.client.close()