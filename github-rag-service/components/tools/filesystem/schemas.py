from pydantic import BaseModel


class FileRequest(BaseModel):
    path: str


class CreateFileRequest(BaseModel):
    path: str
    content: str


class RenameFileRequest(BaseModel):
    old_path: str
    new_path: str


class FileResponse(BaseModel):
    success: bool
    message: str