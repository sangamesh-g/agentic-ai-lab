from tree_sitter import Node

from domain.parsing.parsers.editing.base import BaseCodeParser
from components.tools.code.schemas import SymbolInfo,SymbolType

class PythonCodeParser(BaseCodeParser):

    def __init__(
        self,
        parser,
    ):
        self._parser = parser

    def list_symbols(
        self,
        source: str,
    ) -> list[SymbolInfo]:

        tree = self._parser.parse(
            source.encode("utf-8"),
        )

        results: list[SymbolInfo] = []

        self._walk(
            source,
            tree.root_node,
            "",
            results,
        )

        return results

    def read_symbols(
        self,
        source: str,
        qualified_names: list[str],
    ) -> list[SymbolInfo]:

        lookup = {
            symbol.qualified_name: symbol
            for symbol in self.list_symbols(source)
        }

        return [
            lookup[name]
            for name in qualified_names
            if name in lookup
        ]

    def _walk(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        #
        # We'll implement this next.
        #
        pass