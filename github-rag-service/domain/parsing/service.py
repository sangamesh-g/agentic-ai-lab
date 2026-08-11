import logging
from pathlib import Path

from tree_sitter import Language, Parser
import tree_sitter_python

from domain.parsing.parsers.base import BaseParser
from domain.parsing.models import ParsedChunk, ParsedSymbol
from domain.parsing.parsers.python import PythonParser
from components.tools.code.schemas import SymbolInfo, SymbolEdit


logger = logging.getLogger(__name__)


class CodeParserService:

    def __init__(self):

        # ==========================================================
        # Tree-sitter parsers
        # ==========================================================

        python_language = Language(tree_sitter_python.language())
        python_parser = Parser(python_language)

        # ==========================================================
        # Language parsers
        # ==========================================================

        self._parsers: dict[
            str,
            BaseParser,
        ] = {
            ".py": PythonParser(
                python_parser,
            ),
        }

    # ==============================================================
    # Parser routing
    # ==============================================================

    def parser(
        self,
        file_path: str | None = None,
        extension: str | None = None,
    ) -> BaseParser | None:

        if (
            file_path is None
            and extension is None
        ):
            raise ValueError(
                "Either file_path or extension must be provided"
            )

        if extension is None:
            extension = self._extension(file_path)

        parser = self._parsers.get(extension)

        if parser is None:
            logger.warning(
                "No parser available for extension '%s'"
                "%s",
                extension,
                f" (file: {file_path})" if file_path else "",
            )

            return None

        return parser

    # ==============================================================
    # Parse
    # ==============================================================

    def parse(
        self,
        code: str,
        file_path: str | None = None,
        extension: str | None = None,
    ) -> tuple[
        list[ParsedChunk],
        list[ParsedSymbol],
    ]:

        parser = self.parser(
            file_path=file_path,
            extension=extension,
        )

        if parser is None:
            return [], []

        return parser.parse(code)

    # ==============================================================
    # Symbol reading
    # ==============================================================

    def list_symbols(
        self,
        source: str,
        file_path: str | None = None,
        extension: str | None = None,
    ) -> list[SymbolInfo]:

        parser = self.parser(
            file_path=file_path,
            extension=extension,
        )

        if parser is None:
            return []

        return parser.list_symbols(source)

    def read_symbols(
        self,
        source: str,
        qualified_names: list[str],
        file_path: str | None = None,
        extension: str | None = None,
    ) -> list[SymbolInfo]:

        parser = self.parser(
            file_path=file_path,
            extension=extension,
        )

        if parser is None:
            return []

        return parser.read_symbols(
            source,
            qualified_names,
        )

    # ==============================================================
    # Symbol editing
    # ==============================================================

    def edit_symbols(
        self,
        source: str,
        edits: list[SymbolEdit],
        file_path: str | None = None,
        extension: str | None = None,
    ) -> tuple[str, list[str]]:

        parser = self.parser(
            file_path=file_path,
            extension=extension,
        )

        if parser is None:
            return source, []

        return parser.edit_symbols(
            source,
            edits,
        )

    # ==============================================================
    # Extension
    # ==============================================================

    @staticmethod
    def _extension(
        file_path: str,
    ) -> str:

        return Path(file_path).suffix.lower()