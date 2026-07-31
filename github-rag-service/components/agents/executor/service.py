from components.agents.coding.schemas import (
    CodingResponse,
)
from components.agents.executor.schemas import (
    ExecutionResult,
    FailedOperations,
    FailedOperation,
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
from domain.parsing.parsers.editing.base import (
    BaseCodeParser,
)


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
    ) -> ExecutionResult:

        request = response.filesystem_request

        modified_symbols: set[str] = set()

        created_files: set[str] = set()

        deleted_files: set[str] = set()

        renamed_files: list[
            tuple[str, str]
        ] = []

        failed_operations = FailedOperations()

        #
        # ----------------------------------------------------
        # Rename files
        # ----------------------------------------------------
        #

        for rename in request.rename_files:

            result = await self._rename_file.ainvoke(

                RenameFileRequest(
                    old_path=rename.old_file_path,
                    new_path=rename.new_file_path,
                )

            )

            if result.success:

                renamed_files.append(
                    (
                        rename.old_file_path,
                        rename.new_file_path,
                    )
                )

            else:

                failed_operations.rename_files.append(

                    FailedOperation(
                        request=rename,
                        error=result.message,
                    )

                )

        #
        # ----------------------------------------------------
        # Delete files
        # ----------------------------------------------------
        #

        for delete in request.delete_files:

            result = await self._delete_file.ainvoke(

                DeleteFileRequest(
                    path=delete.file_path,
                )

            )

            if result.success:

                deleted_files.add(
                    delete.file_path,
                )

            else:

                failed_operations.delete_files.append(

                    FailedOperation(
                        request=delete,
                        error=result.message,
                    )

                )

        #
        # ----------------------------------------------------
        # Create files
        # ----------------------------------------------------
        #

        for create in request.create_files:

            result = await self._create_file.ainvoke(

                CreateFileRequest(
                    path=create.file_path,
                    content=create.content,
                )

            )

            if result.success:

                created_files.add(
                    create.file_path,
                )

            else:

                failed_operations.create_files.append(

                    FailedOperation(
                        request=create,
                        error=result.message,
                    )

                )
        #
        # ----------------------------------------------------
        # Symbol edits
        # ----------------------------------------------------
        #

        edits_by_file: dict[
            str,
            list[SymbolEdit],
        ] = {}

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

            if result.success:

                modified_symbols.update(
                    result.modified_symbols,
                )

            else:

                for edit in request.symbol_edits:

                    if edit.file_path == file_path:

                        failed_operations.symbol_edits.append(

                            FailedOperation(
                                request=edit,
                                error="\n".join(result.errors),
                            )

                        )

        success = len(failed_operations) == 0

        return ExecutionResult(

            success=success,

            summary=(
                "Execution completed successfully."
                if success
                else "Execution completed with errors."
            ),

            modified_symbols=sorted(
                modified_symbols,
            ),

            created_files=sorted(
                created_files,
            ),

            deleted_files=sorted(
                deleted_files,
            ),

            renamed_files=renamed_files,

            failed_operations=failed_operations,

        )