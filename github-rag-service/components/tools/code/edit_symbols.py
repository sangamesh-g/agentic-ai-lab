import logging
from pathlib import Path

from langchain_core.tools import tool

from components.tools.code.schemas import (
    CodeEditResponse,
    EditSymbolsRequest,
)
from domain.parsing.service import CodeParserService

logger = logging.getLogger(__name__)


def create_edit_symbols_tool(
    parser: CodeParserService,
    clone_path: Path,
):

    clone_root = clone_path.resolve()

    @tool
    def edit_symbols(
        request: EditSymbolsRequest,
    ) -> CodeEditResponse:
        """
        Apply one or more symbol edits to a source file.

        All edits are applied atomically.
        The file is written only if every edit succeeds.

        Provide code exactly as it should appear in the final file.

        Rules:
        - REPLACE: Provide the complete replacement symbol.
        - INSERT_BEFORE: Provide the complete declaration to insert.
        - APPEND_CHILD: Provide the complete child declaration exactly as it should appear inside the parent. Include any required indentation.

        Do not use placeholders or partial snippets.
        Do not omit decorators, comments, blank lines, or formatting.

        The editor writes the code exactly as provided.
        It does not reformat, auto-indent, or modify the generated code.mainly in appending methods to class(give indentation from starting)
        """

        try:
            path = clone_root.joinpath(request.path).resolve()

            # Security check to prevent path traversal attacks
            if not path.is_relative_to(clone_root):
                raise FileNotFoundError(f"Path traversal attempt: {request.path}")

            if not path.exists():
                return CodeEditResponse(
                    success=False,
                    errors=[
                        f"{request.path} does not exist.",
                    ],
                )

            source = path.read_text(
                encoding="utf-8",
            )

            updated_source, modified = parser.edit_symbols(
                source=source,
                edits=request.edits,
                extension=request.extension,
            )

            path.write_text(
                updated_source,
                encoding="utf-8",
            )

            return CodeEditResponse(
                success=True,
                modified_symbols=modified,
                message="Symbols updated successfully.",
            )

        except Exception as exc:
            logger.error(
                f"Error editing symbols for {request.path}: {exc}", exc_info=True
            )
            return CodeEditResponse(
                success=False,
                errors=[str(exc)],
            )
