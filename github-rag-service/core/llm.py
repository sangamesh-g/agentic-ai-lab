import logging
from collections.abc import AsyncIterator, Callable, Iterator, Sequence
from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.runnables import Runnable, RunnableConfig, RunnableLambda
from langchain_core.tools import BaseTool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from core.config import settings
from core.state import state
from utils.measure import measure_time

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)
Output = TypeVar("Output")


class LLMService:

    def __init__(self):

        self.provider = settings.llm_provider
        self.model = settings.llm_model

        self.clients: list[BaseChatModel] = []

        for key in settings.llm_api_keys:
            api_key = key.get_secret_value()

            if self.provider == "google":

                client = ChatGoogleGenerativeAI(
                    model=self.model,
                    google_api_key=api_key,
                )

            elif self.provider == "groq":

                from langchain_groq import ChatGroq
                client = ChatGroq(
                    model=self.model,
                    api_key=api_key
                )

            else:

                client = ChatOpenAI(
                    model=self.model,
                    api_key=api_key,
                    base_url=settings.llm_base_url,
                )

            self.clients.append(client)

        if not self.clients:
            raise ValueError("Set LLM_API_KEYS to a JSON array with at least one API key.")

        self._next_key_index = 0

        logger.info(
            "Initialized LLM provider=%s model=%s keys=%s",
            self.provider,
            self.model,
            len(self.clients),
        )

    def _get_ordered_clients(self) -> Iterator[BaseChatModel]:
        # No suspension point between reading and advancing the index.
        start = self._next_key_index
        self._next_key_index = (start + 1) % len(self.clients)
        return iter(self.clients[start:] + self.clients[:start])

    @measure_time("LLMService.generate")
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

        response = await state.cache.get_llm(
            messages,
            self.model,
        )

        if response:
            if stream:
                async def cached_stream() -> AsyncIterator[str]:
                    yield response

                return cached_stream()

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
            text = str(response.text)
            await state.cache.set_llm(
                messages,
                self.model,
                text,
            )

            return text

        except Exception:
            logger.exception(
                "LLM generation failed (provider=%s, model=%s)",
                self.provider,
                self.model,
            )

            raise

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

    @staticmethod
    def _is_retryable_error(exc: Exception) -> bool:

        status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)

        # HTTP rate limits
        if status_code == 429:
            return True

        # Temporary server failures
        if status_code in {500, 502, 503, 504}:
            return True

        # Google quota exhaustion can also appear as 403
        quota_errors = (
            "resource_exhausted",
            "quota exceeded",
            "quota_exceeded",
            "rate limit",
            "rate_limit_exceeded",
        )

        error_message = str(exc).lower()
        return any(error in error_message for error in quota_errors)


    async def _invoke(
        self,
        messages: list[BaseMessage],
        prepare: Callable[[BaseChatModel], Runnable[list[BaseMessage], Output]],
        config: RunnableConfig | None = None,
    ) -> Output:
        last_error = None
        for attempt, client in enumerate(self._get_ordered_clients(), start=1):
            llm = prepare(client)
            try:
                return await llm.ainvoke(messages, config=config)
            except Exception as exc:
                if not self._is_retryable_error(exc):
                    raise
                last_error = exc
                logger.warning(
                    "LLM attempt %s/%s failed (%s)",
                    attempt,
                    len(self.clients),
                    type(exc).__name__,
                )

        raise RuntimeError("All configured LLM API keys failed.") from last_error

    async def ainvoke(self, messages: list[BaseMessage]) -> AIMessage:
        return await self._invoke(messages, lambda client: client)

    def _token_options(self, max_tokens: int | None) -> dict[str, int]:
        if max_tokens is None:
            return {}
        key = "max_output_tokens" if self.provider == "google" else "max_tokens"
        return {key: max_tokens}

    async def _generate(
        self,
        messages: list[BaseMessage],
        temperature: float,
        max_tokens: int | None,
        timeout: float | None = None,
        response_model: type[T] | None = None,
        **kwargs,
    ) -> AIMessage | T:
        def prepare(client: BaseChatModel) -> Runnable:
            llm = (
                client.with_structured_output(response_model)
                if response_model is not None
                else client
            )
            return llm.bind(
                temperature=temperature,
                timeout=timeout,
                **self._token_options(max_tokens),
                **kwargs,
            )

        return await self._invoke(messages, prepare)

    async def _stream(
        self,
        messages: list[BaseMessage],
        temperature: float,
        max_tokens: int | None,
        timeout: float | None = None,
        **kwargs,
    ) -> AsyncIterator[str]:

        last_error = None

        for attempt, client in enumerate(self._get_ordered_clients(), start=1):

            started = False

            try:

                llm = client.bind(
                    temperature=temperature,
                    timeout=timeout,
                    **self._token_options(max_tokens),
                    **kwargs,
                )

                async for chunk in llm.astream(messages):

                    text = str(chunk.text)
                    if text:

                        started = True
                        yield text

                return

            except Exception as exc:

                if started or not self._is_retryable_error(exc):
                    raise

                last_error = exc

                logger.warning(
                    "LLM streaming attempt %s/%s failed before output (%s)",
                    attempt,
                    len(self.clients),
                    type(exc).__name__,
                )

        raise RuntimeError(
            "All configured LLM API keys failed during streaming."
        ) from last_error


    def bind_tools(
        self, tools: Sequence[BaseTool]
    ) -> Runnable[list[BaseMessage], AIMessage]:
        async def invoke(
            messages: list[BaseMessage], config: RunnableConfig
        ) -> AIMessage:
            return await self._invoke(
                messages, lambda client: client.bind_tools(tools), config
            )

        return RunnableLambda(invoke)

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
