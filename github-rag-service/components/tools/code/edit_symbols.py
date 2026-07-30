from pathlib import Path

from langchain_core.tools import tool

from domain.parsing.parsers.editing.base import BaseCodeParser
from components.tools.code.schemas import (
    CodeEditResponse,
    EditSymbolsRequest,
)


def create_edit_symbols_tool(
    parser: BaseCodeParser,
):

    @tool
    def edit_symbols(
        request: EditSymbolsRequest,
    ) -> CodeEditResponse:
        """
        Apply one or more symbol edits to a source file.

        All edits are applied atomically.
        The file is written only if every edit succeeds.

        Code must be provided exactly as it should appear in the file.(mainly Indentation)

        - REPLACE: Provide the complete replacement symbol.
        - INSERT_BEFORE: Provide the complete declaration to insert.
        - APPEND_CHILD: Provide the complete child declaration.even if appending a function in class,give me the code with indentation from line 1.

        Do not use placeholders or partial snippets.
        Preserve the desired formatting, indentation, blank lines, decorators,
        and comments. The editor writes the code exactly as provided and does not
        reformat or auto-indent it.
        ...
        The editor writes the code exactly as provided and does not reformat,
        auto-indent, or modify the generated code.
        """

        path = Path(request.path)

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

        try:

            updated_source, modified = parser.edit_symbols(
                source=source,
                edits=request.edits,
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

            return CodeEditResponse(
                success=False,
                errors=[str(exc)],
            )