from pathlib import Path
import logging
from typing import Sequence
from langchain_core.tools import tool

from components.tools.filesystem.schemas import (
    CreateFileRequest,
    DeleteFileRequest,
    FileResponse,
    ReadFileRequest,
    RenameFileRequest,
)

logger = logging.getLogger(__name__)

def create_filesystem_tools(clone_path: Path) -> Sequence[tool]:
    """Creates all filesystem tools, injecting the clone_path dependency."""

    @tool
    def read_file(request: ReadFileRequest) -> str:
        """
        Read the complete contents of a file.
        """
        try:
            path = clone_path.joinpath(request.path).resolve()
            if not path.is_relative_to(clone_path):
                raise FileNotFoundError(f"Path traversal attempt: {request.path}")

            if not path.exists():
                return f"Error: File not found at '{request.path}'"

            return path.read_text(encoding="utf-8")
        except Exception as e:
            logger.error(f"Error reading file {request.path}: {e}", exc_info=True)
            return str(e)

    @tool
    def create_file(request: CreateFileRequest) -> FileResponse:
        """
        Create a new file.
        """
        try:
            path = clone_path.joinpath(request.path).resolve()
            if not path.is_relative_to(clone_path):
                raise FileNotFoundError(f"Path traversal attempt: {request.path}")

            if path.exists():
                return FileResponse(
                    success=False,
                    message=f"{request.path} already exists.",
                )

            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(request.content, encoding="utf-8")

            return FileResponse(success=True, message="File created.")
        except Exception as e:
            logger.error(f"Error creating file {request.path}: {e}", exc_info=True)
            return FileResponse(
                success=False,
                message=str(e),
            )

    @tool
    def delete_file(request: DeleteFileRequest) -> FileResponse:
        """
        Delete a file.
        """
        try:
            path = clone_path.joinpath(request.path).resolve()
            if not path.is_relative_to(clone_path):
                raise FileNotFoundError(f"Path traversal attempt: {request.path}")

            if not path.exists():
                return FileResponse(
                    success=False,
                    message=f"{request.path} does not exist.",
                )

            path.unlink()

            return FileResponse(success=True, message="File deleted.")
        except Exception as e:
            logger.error(f"Error deleting file {request.path}: {e}", exc_info=True)
            return FileResponse(
                success=False,
                message=str(e),
            )

    @tool
    def rename_file(request: RenameFileRequest) -> FileResponse:
        """
        Rename or move a file.
        """
        try:
            source = clone_path.joinpath(request.old_path).resolve()
            destination = clone_path.joinpath(request.new_path).resolve()

            if not source.is_relative_to(clone_path):
                raise FileNotFoundError(f"Path traversal attempt on source: {request.old_path}")
            if not destination.is_relative_to(clone_path):
                raise FileNotFoundError(f"Path traversal attempt on destination: {request.new_path}")

            if not source.exists():
                return FileResponse(
                    success=False,
                    message=f"{request.old_path} does not exist.",
                )

            if destination.exists():
                return FileResponse(
                    success=False,
                    message=f"{request.new_path} already exists.",
                )

            destination.parent.mkdir(parents=True, exist_ok=True)
            source.rename(destination)

            return FileResponse(success=True, message="File renamed.")
        except Exception as e:
            logger.error(f"Error renaming file from {request.old_path} to {request.new_path}: {e}", exc_info=True)
            return FileResponse(
                success=False,
                message=str(e),
            )

    return [read_file, create_file, delete_file, rename_file]