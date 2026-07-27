from pydantic import BaseModel, Field

from components.agents.planner.schemas import ImplementationTask
from components.context.schemas import RetrievedContext


class CodingRequest(BaseModel):

    goal: str

    task: ImplementationTask

    context: RetrievedContext


class FileModification(BaseModel):

    file_path: str

    summary: str

    patch: str


class FileCreation(BaseModel):

    file_path: str

    content: str


class FileDeletion(BaseModel):

    file_path: str

    reason: str


class CodingResponse(BaseModel):

    summary: str

    modified_files: list[FileModification] = Field(
        default_factory=list,
    )

    created_files: list[FileCreation] = Field(
        default_factory=list,
    )

    deleted_files: list[FileDeletion] = Field(
        default_factory=list,
    )