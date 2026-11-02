from dataclasses import dataclass


@dataclass(slots=True)
class EditOperation:
    start_byte: int
    end_byte: int
    replacement: str
    qualified_name: str
