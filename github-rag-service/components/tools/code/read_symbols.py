from pathlib import Path

from langchain_core.tools import tool

from domain.parsing.service import CodeParserService
from components.tools.code.schemas import (
    ReadSymbolsRequest,
    SymbolInfo,
)


def create_read_symbols_tool(
    parser: CodeParserService,
):

    @tool
    def read_symbols(
        request: ReadSymbolsRequest,
    ) -> list[SymbolInfo]:
        """
        Read one or more symbols from a source file.

        Symbols are identified by their qualified names.
        Returns the complete source for each requested symbol.

        Examples:
        - UserService
        - UserService.login
        - create_user
        """

        path = Path(request.path)

        if not path.exists():
            raise FileNotFoundError(request.path)

        source = path.read_text(
            encoding="utf-8",
        )

        return parser.read_symbols(
            source=source,
            qualified_names=request.qualified_names,
            extension=request.extension,
        )

    return read_symbols
