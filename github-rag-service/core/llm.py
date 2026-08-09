import logging
from core.logging import error_summary
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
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
from collections.abc import Sequence
from langchain_core.tools import BaseTool

T = TypeVar("T", bound=BaseModel)

class LLMService:

    def __init__(self):

        self.provider = settings.llm_provider

        self.model = settings.llm_model

        if self.provider == "google":
            self.client = ChatGoogleGenerativeAI(
                model=self.model,
                google_api_key=settings.llm_api_key,
            )

        else:
            self.client = ChatOpenAI(
                model=self.model,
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

    def bind_tools(
        self,
        tools: Sequence[BaseTool],
    ):
        """
        Bind tools to the underlying provider model.

        The provider-specific implementation remains inside LLMService.
        Agents do not need to know whether the model is Gemini, Ollama,
        OpenAI, etc.
        """

        return self.client.bind_tools(tools)


    @staticmethod
    def extract_text(
        message: AIMessage,
    ) -> str:
        """
        Extract textual content from a provider-normalized AIMessage.

        Different providers may represent AIMessage.content differently:

            str
            list[str]
            list[dict[str, Any]]

        Tool calls must be read from message.tool_calls and are handled
        separately by the agent.
        """

        content = message.content

        if isinstance(content, str):
            return content.strip()

        if not isinstance(content, list):
            return ""

        parts: list[str] = []

        for block in content:

            if isinstance(block, str):
                parts.append(block)
                continue

            if not isinstance(block, dict):
                continue

            if block.get("type") != "text":
                continue

            text = block.get("text")

            if isinstance(text, str):
                parts.append(text)

        return "\n".join(parts).strip()