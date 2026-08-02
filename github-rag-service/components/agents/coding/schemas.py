from pydantic import BaseModel, Field
from typing import Literal
from db.models import SymbolType
from components.agents.planner.schemas import ImplementationTask
from components.context.schemas import RetrievedContext
from components.agents.planner.schemas import PlanningIteration

class CodingRequest(BaseModel):

    goal: str

    task: ImplementationTask

    context: RetrievedContext

    history: list[PlanningIteration]

from enum import Enum

class FileLanguage(str, Enum):
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    GO = "go"
    RUST = "rust"
    CSHARP = "csharp"
    CPP = "cpp"
    HTML = "html"
    CSS = "css"
    JSON = "json"
    YAML = "yaml"
    MARKDOWN = "markdown"

class SymbolEditOperation(str, Enum):
    REPLACE = "replace"
    INSERT_BEFORE = "insert_before"
    INSERT_AFTER = "insert_after"
    DELETE = "delete"

class SymbolEditRequest(BaseModel):

    description: str

    operation: SymbolEditOperation

    language: FileLanguage

    file_path: str

    symbol_type: SymbolType

    qualified_name: str = Field(
        description="Qualified name of the target symbol."
    )

    new_content: str | None = None


class CreateFileRequest(BaseModel):

    file_path: str

    content: str


class DeleteFileRequest(BaseModel):

    file_path: str


class RenameFileRequest(BaseModel):

    old_file_path: str

    new_file_path: str


class FileSystemRequest(BaseModel):

    symbol_edits: list[SymbolEditRequest] = Field(
        default_factory=list,
    )

    create_files: list[CreateFileRequest] = Field(
        default_factory=list,
    )

    delete_files: list[DeleteFileRequest] = Field(
        default_factory=list,
    )

    rename_files: list[RenameFileRequest] = Field(
        default_factory=list,
    )


class CodingResponse(BaseModel):

    summary: str

    filesystem_request: FileSystemRequest