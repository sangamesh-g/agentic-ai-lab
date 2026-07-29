from tree_sitter import Language
from tree_sitter import Parser
from tree_sitter_python import language as python_language

from domain.parsing.parsers.chunking.python import PythonParser


class ParsingService:

    def __init__(self) -> None:
        parser = Parser()
        parser.language = Language(
            python_language()
        )
        self._python_parser = PythonParser(
            parser
        )

    def parse(
        self,
        language: str,
        code: str,
    ):
        normalized = language.lower()

        if normalized in ("python", "py"):
            return self._python_parser.parse(
                code
            )

        return (
            [],
            [],
        )
