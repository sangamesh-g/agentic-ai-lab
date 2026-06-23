from dataclasses import dataclass


@dataclass
class ParsedChunk:
    chunk_type: str
    symbol_name: str | None
    parent_qualified_name: str | None
    start_line: int
    end_line: int
    content: str

@dataclass
class ParsedSymbol:
    symbol_name: str
    symbol_type: str
    parent_symbol: str | None
    parent_qualified_name: str | None
    qualified_name: str
    signature: str | None
    start_line: int
    end_line: int

'''
Why I initially used dataclass

Because ParsedChunk is:
Internal object
    ↓
Parser output
    ↓
Immediately consumed

Not:
API Request
API Response
Database Model
External Input

For pure in-memory data transfer:

@dataclass
class ParsedChunk:
    ...

is lightweight and fast.
'''