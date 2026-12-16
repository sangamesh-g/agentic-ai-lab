from collections.abc import AsyncIterator
from typing import TypeVar

from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from core.llm import LLMService
from core.state import state

T = TypeVar("T", bound=BaseModel)


class FakeLLM(LLMService):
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
        if stream and response_model is not None:
            raise ValueError("Streaming is not supported with structured output.")

        cached = await state.cache.get_fake_llm(messages)
        if cached is not None:
            if response_model is not None:
                return response_model.model_validate_json(cached)
            if stream:

                async def replay() -> AsyncIterator[str]:
                    yield cached

                return replay()
            return cached

        result = await super().generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            timeout=timeout,
            response_model=response_model,
            **kwargs,
        )
        if stream:

            async def record_stream() -> AsyncIterator[str]:
                parts = []
                async for part in result:
                    parts.append(part)
                    yield part
                await state.cache.set_llm(messages, self.model, "".join(parts))
                await state.cache.set_fake_llm(messages, "".join(parts))

            return record_stream()

        text = result.model_dump_json() if isinstance(result, BaseModel) else result
        await state.cache.set_fake_llm(messages, text)
        return result
