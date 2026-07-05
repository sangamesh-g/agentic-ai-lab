from dataclasses import dataclass
from enum import Enum


class ChunkType(str, Enum):
    MODULE = "MODULE"
    GLOBAL = "GLOBAL"
    CLASS = "CLASS"
    METHOD = "METHOD"
    FUNCTION = "FUNCTION"


class SymbolType(str, Enum):
    MODULE = "MODULE"
    IMPORT = "IMPORT"
    GLOBAL_VARIABLE = "GLOBAL_VARIABLE"
    GLOBAL_CONSTANT = "GLOBAL_CONSTANT"
    CLASS = "CLASS"
    CLASS_VARIABLE = "CLASS_VARIABLE"
    FUNCTION = "FUNCTION"
    METHOD = "METHOD"


@dataclass(slots=True)
class ParsedChunk:
    chunk_type: ChunkType
    qualified_name: str
    start_line: int
    end_line: int
    content: str


@dataclass(slots=True)
class ParsedSymbol:
    name: str
    type: SymbolType
    qualified_name: str
    chunk_id: str
    start_line: int
    end_line: int
