from typing import Any

from core.opik import opik


class OpikTracing:

    def start_trace(
        self,
        *,
        name: str,
        input: dict | None = None,
    ):

        return opik.trace(
            name=name,
            input=input,
        )

    def end_trace(
        self,
        trace,
        *,
        output: Any = None,
        metadata: dict | None = None,
        error: Exception | None = None,
    ):

        if trace is None:
            return

        meta = metadata or {}

        if error:

            meta.update(
                {
                    "status": "error",
                    "error": str(error),
                    "exception": type(error).__name__,
                }
            )

        else:

            meta["status"] = "success"

        trace.update(
            output=output,
            metadata=meta,
        )

        trace.end()

    def start_span(
        self,
        trace,
        *,
        name: str,
        input=None,
    ):

        if trace is None:
            return None

        return trace.span(
            name=name,
            input=input,
        )

    def end_span(
        self,
        span,
        *,
        output=None,
        metadata=None,
        error: Exception | None = None,
    ):

        if span is None:
            return

        meta = metadata or {}

        if error:

            meta.update(
                {
                    "status": "error",
                    "error": str(error),
                    "exception": type(error).__name__,
                }
            )

        else:

            meta["status"] = "success"

        span.update(
            output=output,
            metadata=meta,
        )

        span.end()