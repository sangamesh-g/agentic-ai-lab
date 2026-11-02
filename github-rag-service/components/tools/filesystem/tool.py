import logging
from collections.abc import Sequence
from pathlib import Path

from langchain_core.tools import tool

from components.tools.filesystem.schemas import (
    CreateFileRequest,
    DeleteFileRequest,
    FileResponse,
    ReadFileRequest,
    RenameFileRequest,
)

logger = logging.getLogger(__name__)


def create_filesystem_tools(
    clone_path: Path,
    *,
    readonly: bool = False,
) -> Sequence[tool]:
    """Creates all filesystem tools, injecting the clone_path dependency."""

    clone_root = clone_path.resolve()

    @tool
    def read_file(request: ReadFileRequest) -> str:
        """
        Read the complete contents of a text file from the repository.
        """

        try:
            path = (clone_root / request.path).resolve()

            if not path.is_relative_to(clone_root):
                raise FileNotFoundError(f"Path traversal attempt: {request.path}")

            if not path.exists():
                return f"Error: File not found at '{request.path}'"

            if not path.is_file():
                return f"Error: Path is not a file: '{request.path}'"

            data = path.read_bytes()

            # Detect Unicode BOMs.
            if data.startswith(b"\xff\xfe\x00\x00"):
                encoding = "utf-32-le"

            elif data.startswith(b"\x00\x00\xfe\xff"):
                encoding = "utf-32-be"

            elif data.startswith(b"\xff\xfe"):
                encoding = "utf-16-le"

            elif data.startswith(b"\xfe\xff"):
                encoding = "utf-16-be"

            elif data.startswith(b"\xef\xbb\xbf"):
                encoding = "utf-8-sig"

            else:
                encoding = "utf-8"

            try:
                return data.decode(encoding)

            except UnicodeDecodeError:
                return f"Error: '{request.path}' is not valid {encoding} text."

        except Exception as e:
            logger.error(
                "Error reading file %s: %s",
                request.path,
                e,
                exc_info=True,
            )

            return str(e)

    @tool
    def create_file(request: CreateFileRequest) -> FileResponse:
        """
        Create a new file.
        """
        try:
            path = (clone_root / request.path).resolve()
            if not path.is_relative_to(clone_root):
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
            path = (clone_root / request.path).resolve()
            if not path.is_relative_to(clone_root):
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
            source = (clone_root / request.old_path).resolve()
            destination = (clone_root / request.new_path).resolve()

            if not source.is_relative_to(clone_root):
                raise FileNotFoundError(
                    f"Path traversal attempt on source: {request.old_path}"
                )
            if not destination.is_relative_to(clone_root):
                raise FileNotFoundError(
                    f"Path traversal attempt on destination: {request.new_path}"
                )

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
            logger.error(
                f"Error renaming file from {request.old_path} to {request.new_path}: {e}",
                exc_info=True,
            )
            return FileResponse(
                success=False,
                message=str(e),
            )

    if readonly:
        return [read_file]

    return [read_file, create_file, delete_file, rename_file]
