from pathlib import Path

from tree_sitter import Parser
import tree_sitter_python

from domain.parsing.parsers.python import (
    PythonParser,
)

from domain.parsing.base import BaseParser


class CodeParserManager:

    def __init__(self):

        # ==========================================================
        # Tree-sitter parsers
        # ==========================================================

        python_parser = Parser(
            tree_sitter_python.language(),
        )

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
    ) -> BaseParser:

        if (
            file_path is None
            and extension is None
        ):
            raise ValueError(
                "Either file_path or extension "
                "must be provided"
            )

        if extension is None:

            extension = self._extension(
                file_path,
            )

        parser = self._parsers.get(
            extension,
        )

        if parser is None:

            raise ValueError(
                f"Unsupported language "
                f"for file: {file_path}"
            )

        return parser

    # ==============================================================
    # Extension
    # ==============================================================

    @staticmethod
    def _extension(
        file_path: str,
    ) -> str:

        return Path(
            file_path,
        ).suffix.lower()