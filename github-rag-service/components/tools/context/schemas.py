# ==================================================================================================================================
# contextmanagement
# =================================================================================================================================================
from enum import Enum

from pydantic import BaseModel, Field

from components.context.schemas import RetrievedContext


class ContextOperation(str, Enum):
    ADD = "add"
    REMOVE = "remove"
    REPLACE = "replace"
    CLEAR = "clear"


class ContextEdit(BaseModel):
    """
    One context modification.

    ADD:
        Append chunks.

    REMOVE:
        Remove chunks matching qualified names.

    REPLACE:
        Replace existing chunk(s) with the supplied chunks.

    CLEAR:
        Remove all context.
    """

    operation: ContextOperation

    chunk_ids: list[int] = Field(
        default_factory=list,
    )

    chunks: RetrievedContext = Field(
        default_factory=RetrievedContext,
    )


class ContextEditRequest(BaseModel):
    edits: list[ContextEdit] = Field(
        default_factory=list,
    )
