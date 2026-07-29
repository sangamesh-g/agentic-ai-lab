from enum import Enum

from pydantic import BaseModel, Field

class SymbolType(str, Enum):
    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    GLOBAL = "global"

class SymbolOperation(str, Enum):
    REPLACE = "replace"
    DELETE = "delete"
    INSERT_BEFORE = "insert_before"
    INSERT_AFTER = "insert_after"
    APPEND = "append"


class SymbolInfo(BaseModel):

    qualified_name: str

    symbol_type: SymbolType

    start_byte: int
    end_byte: int

    start_line: int
    end_line: int

    source: str
    children: list[str] = Field(default_factory=list)


class ReadSymbolsRequest(BaseModel):
    path: str
    qualified_names: list[str]


class SymbolEdit(BaseModel):
    operation: SymbolOperation

    qualified_name: str | None = None

    code: str | None = None


class EditSymbolsRequest(BaseModel):
    path: str

    edits: list[SymbolEdit] = Field(default_factory=list)


class CodeEditResponse(BaseModel):

    success: bool

    modified_symbols: list[str] = Field(default_factory=list)

    errors: list[str] = Field(default_factory=list)

    message: str = ""