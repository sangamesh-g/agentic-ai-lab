from enum import Enum

from pydantic import BaseModel, Field, model_validator
from domain.parsing.models import SymbolType


class SymbolOperation(str, Enum):
    REPLACE = "replace"
    DELETE = "delete"
    INSERT_BEFORE = "insert_before"
    APPEND_CHILD = "append_child"


class SymbolInfo(BaseModel):

    qualified_name: str

    symbol_type: SymbolType

    start_byte: int
    end_byte: int

    body_start_byte: int | None = None
    body_end_byte: int | None = None

    start_line: int
    end_line: int

    source: str
    children: list[str] = Field(default_factory=list)

    indentation: str = ""


class ReadSymbolsRequest(BaseModel):
    path: str
    extension: str | None = None
    qualified_names: list[str]


class SymbolEdit(BaseModel):
    operation: SymbolOperation

    qualified_name: str | None = None

    code: str | None = None

    @model_validator(mode="after")
    def validate(self):
        if self.operation != SymbolOperation.APPEND_CHILD and not self.qualified_name:
            raise ValueError("qualified_name is required.")
        return self


class EditSymbolsRequest(BaseModel):
    path: str
    extension: str | None = None

    edits: list[SymbolEdit] = Field(default_factory=list)


class CodeEditResponse(BaseModel):

    success: bool

    modified_symbols: list[str] = Field(default_factory=list)

    errors: list[str] = Field(default_factory=list)

    message: str = ""
