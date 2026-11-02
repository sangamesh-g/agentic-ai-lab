from dataclasses import dataclass
from enum import Enum


class GitChangeType(str, Enum):
    ADDED = "A"
    MODIFIED = "M"
    DELETED = "D"
    RENAMED = "R"


@dataclass(slots=True)
class GitFileChange:
    change_type: GitChangeType
    old_path: str | None
    new_path: str | None
