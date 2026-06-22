from dataclasses import dataclass


@dataclass
class ParsedChunk:
    chunk_type: str
    symbol_name: str | None
    parent_symbol: str | None
    start_line: int
    end_line: int
    content: str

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