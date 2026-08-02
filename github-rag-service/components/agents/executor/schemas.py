from pydantic import BaseModel,Field

from components.agents.coding.schemas import (
    SymbolEditRequest,
    CreateFileRequest,
    DeleteFileRequest,
    RenameFileRequest,
)
from typing import TypeVar,Generic
T = TypeVar("T")


class FailedOperation(BaseModel, Generic[T]):
    request: T
    error: str

class FailedOperations(BaseModel):

    symbol_edits: list[
        FailedOperation[SymbolEditRequest]
    ] = Field(default_factory=list)

    create_files: list[
        FailedOperation[CreateFileRequest]
    ] = Field(default_factory=list)

    delete_files: list[
        FailedOperation[DeleteFileRequest]
    ] = Field(default_factory=list)

    rename_files: list[
        FailedOperation[RenameFileRequest]
    ] = Field(default_factory=list)


class ExecutionResult(BaseModel):

    success: bool

    summary: str

    modified_symbols: list[str] = Field(
        default_factory=list,
    )

    created_files: list[str] = Field(
        default_factory=list,
    )

    deleted_files: list[str] = Field(
        default_factory=list,
    )

    renamed_files: list[tuple[str, str]] = Field(
        default_factory=list,
    )

    errors: list[FailedOperations] = Field(
        default_factory=list,
    )