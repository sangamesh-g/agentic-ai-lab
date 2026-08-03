from pydantic import BaseModel

from components.agents.coding.schemas import (
    FileSystemRequest,
)


class ReviewDecision(BaseModel):

    approved: bool

    filesystem_request: FileSystemRequest | None = None

    comment: str | None = None