from langchain_core.tools import tool

from components.context.schemas import RetrievedContext
from components.tools.context.schemas import (
    ContextEditRequest,
    ContextOperation,
)


def create_context_manager_tool(
    context: RetrievedContext,
):

    @tool
    def context_manager(
        request: ContextEditRequest,
    ) -> str:
        """
        Modify the current working context.

        Use this tool to:

        - remove irrelevant chunks
        - replace outdated chunks
        - add additional chunks
        - clear the current context

        This tool only edits the in-memory context.
        It never retrieves repository data.
        """

        for edit in request.edits:

            if edit.operation == ContextOperation.CLEAR:
                context.chunks.clear()
                continue

            if edit.operation == ContextOperation.ADD:
                context.chunks.extend(edit.chunks.chunks)
                continue

            if edit.operation == ContextOperation.REMOVE:
                context.chunks = [
                    chunk
                    for chunk in context.chunks
                    if chunk.chunk_id not in edit.chunk_ids
                ]
                continue

            if edit.operation == ContextOperation.REPLACE:

                context.chunks = [
                    chunk
                    for chunk in context.chunks
                    if chunk.chunk_id not in edit.chunk_ids
                ]

                context.chunks.extend(edit.chunks.chunks)

        return context

    return context_manager