import logging
from pathlib import Path

from langchain_core.tools import tool

from components.tools.code.schemas import (
    ReadSymbolsRequest,
    SymbolInfo,
)
from domain.parsing.service import CodeParserService

logger = logging.getLogger(__name__)


def create_read_symbols_tool(
    parser: CodeParserService,
    clone_path: Path,
):

    clone_root = clone_path.resolve()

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

        try:
            path = clone_root.joinpath(request.path).resolve()
            if not path.is_relative_to(clone_root):
                raise FileNotFoundError(f"Path traversal attempt: {request.path}")

            if not path.exists():
                logger.warning(f"File not found for reading symbols: {request.path}")
                return []

            source = path.read_text(encoding="utf-8")

            return parser.read_symbols(
                source=source,
                qualified_names=request.qualified_names,
                extension=request.extension,
            )
        except Exception as e:
            logger.error(
                f"Error reading symbols from {request.path}: {e}", exc_info=True
            )
            return []

    return read_symbols
