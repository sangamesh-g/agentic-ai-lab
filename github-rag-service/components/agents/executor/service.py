from pathlib import Path
from components.agents.coding.schemas import (
    FileSystemRequest,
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
    create_filesystem_tools,
)
from domain.parsing.service import CodeParserService
from domain.tree.service import RepositoryTreeService
from sqlalchemy.ext.asyncio import AsyncSession


class ExecutorService:

    def __init__(
        self,
        db: AsyncSession,
        parser: CodeParserService,
        clone_path: str,
    ):

        self._clone_path = clone_path
        self._tree_service = RepositoryTreeService(db)

        tools = create_filesystem_tools(Path(clone_path))
        tool_map = {tool.name: tool for tool in tools}

        self._edit_symbols = create_edit_symbols_tool(
            parser, Path(clone_path)
        )

        self._create_file = tool_map["create_file"]

        self._delete_file = tool_map["delete_file"]

        self._rename_file = tool_map["rename_file"]

    async def execute(
        self,
        request: FileSystemRequest,
        repository_id: int,
    ) -> ExecutionResult:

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

            edit_request = EditSymbolsRequest(
                path=file_path,
                edits=edits,
            )

            result = await self._edit_symbols.ainvoke(
                edit_request
            )

            if result.success:

                modified_symbols.update(
                    result.modified_symbols,
                )

            else:

                failed_operations.symbol_edits.append(

                    FailedOperation(
                        request=edit_request,
                        error=result.message,
                    )

                )

        success = len(failed_operations) == 0

        if (
            modified_symbols
            or created_files
            or deleted_files
            or renamed_files
        ):
            await self._tree_service.generate_and_save_tree(
                repository_id=repository_id,
                clone_path=self._clone_path,
            )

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
