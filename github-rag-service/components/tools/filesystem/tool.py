from pathlib import Path

from langchain_core.tools import tool

from components.tools.filesystem.schemas import (
    CreateFileRequest,
    DeleteFileRequest,
    FileResponse,
    ReadFileRequest,
    RenameFileRequest,
)


class FilesystemTool:

    @tool
    def read_file(
        request: ReadFileRequest,
    ) -> str:
        """
        Read the complete contents of a file.
        """
        return Path(request.path).read_text(encoding="utf-8")

    @tool
    def create_file(
        request: CreateFileRequest,
    ) -> FileResponse:
        """
        Create a new file.
        """

        path = Path(request.path)

        if path.exists():
            return FileResponse(
                success=False,
                message=f"{request.path} already exists.",
            )

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        path.write_text(
            request.content,
            encoding="utf-8",
        )

        return FileResponse(
            success=True,
            message="File created.",
        )

    @tool
    def delete_file(
        request: DeleteFileRequest,
    ) -> FileResponse:
        """
        Delete a file.
        """

        path = Path(request.path)

        if not path.exists():
            return FileResponse(
                success=False,
                message=f"{request.path} does not exist.",
            )

        path.unlink()

        return FileResponse(
            success=True,
            message="File deleted.",
        )

    @tool
    def rename_file(
        request: RenameFileRequest,
    ) -> FileResponse:
        """
        Rename or move a file.
        """

        source = Path(request.old_path)
        destination = Path(request.new_path)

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

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        source.rename(destination)

        return FileResponse(
            success=True,
            message="File renamed.",
        )