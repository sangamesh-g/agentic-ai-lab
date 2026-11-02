from pydantic import BaseModel


class ReadFileRequest(BaseModel):
    path: str


class CreateFileRequest(BaseModel):
    path: str
    content: str


class DeleteFileRequest(BaseModel):
    path: str


class RenameFileRequest(BaseModel):
    old_path: str
    new_path: str


class FileResponse(BaseModel):
    success: bool
    message: str
