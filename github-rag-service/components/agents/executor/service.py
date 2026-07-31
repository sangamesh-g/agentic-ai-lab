from components.agents.coding.schemas import (
    CodingResponse,
)
from components.tools.code.edit_symbols import (
    create_edit_symbols_tool,
)
from components.tools.code.schemas import (
    EditSymbolsRequest,
    SymbolEdit,
)
from components.tools.filesystem.schemas import (
    CreateFileRequest,
    DeleteFileRequest,
    RenameFileRequest,
)
from components.tools.filesystem.tool import (
    FilesystemTool,
)
from domain.parsing.parsers.editing.base import BaseCodeParser


class ExecutorService:

    def __init__(
        self,
        parser: BaseCodeParser,
    ):

        filesystem = FilesystemTool()

        self._edit_symbols = create_edit_symbols_tool(
            parser,
        )

        self._create_file = filesystem.create_file

        self._delete_file = filesystem.delete_file

        self._rename_file = filesystem.rename_file

    async def execute(
        self,
        response: CodingResponse,
    ):

        request = response.filesystem_request

        #
        # rename first
        #

        for rename in request.rename_files:

            result = await self._rename_file.ainvoke(

                RenameFileRequest(
                    old_path=rename.old_file_path,
                    new_path=rename.new_file_path,
                )

            )

            if not result.success:
                raise RuntimeError(result.message)

        #
        # delete
        #

        for delete in request.delete_files:

            result = await self._delete_file.ainvoke(

                DeleteFileRequest(
                    path=delete.file_path,
                )

            )

            if not result.success:
                raise RuntimeError(result.message)

        #
        # create
        #

        for create in request.create_files:

            result = await self._create_file.ainvoke(

                CreateFileRequest(
                    path=create.file_path,
                    content=create.content,
                )

            )

            if not result.success:
                raise RuntimeError(result.message)

        #
        # symbol edits
        #

        edits_by_file: dict[str, list[SymbolEdit]] = {}

        for edit in request.symbol_edits:

            edits_by_file.setdefault(
                edit.file_path,
                [],
            ).append(

                SymbolEdit(
                    operation=edit.operation,
                    qualified_name=edit.qualified_name,
                    symbol_type=edit.symbol_type,
                    new_content=edit.new_content,
                )

            )

        for file_path, edits in edits_by_file.items():

            result = await self._edit_symbols.ainvoke(

                EditSymbolsRequest(
                    path=file_path,
                    edits=edits,
                )

            )

            if not result.success:
                raise RuntimeError(
                    "\n".join(result.errors)
                )