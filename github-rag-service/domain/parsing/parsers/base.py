from abc import ABC, abstractmethod
import re

from tree_sitter import Node

from domain.parsing.models import (
    ParsedChunk,
    ParsedSymbol,
)

from components.tools.code.schemas import (
    SymbolInfo,
    SymbolEdit,
)


class BaseParser(ABC):

    # ==============================================================
    # Chunking
    # ==============================================================

    @abstractmethod
    def parse(
        self,
        code: str,
    ) -> tuple[
        list[ParsedChunk],
        list[ParsedSymbol],
    ]:
        raise NotImplementedError

    # ==============================================================
    # Symbol reading
    # ==============================================================

    @abstractmethod
    def list_symbols(
        self,
        source: str,
    ) -> list[SymbolInfo]:
        raise NotImplementedError

    @abstractmethod
    def read_symbols(
        self,
        source: str,
        qualified_names: list[str],
    ) -> list[SymbolInfo]:
        raise NotImplementedError

    # ==============================================================
    # Symbol editing
    # ==============================================================

    @abstractmethod
    def edit_symbols(
        self,
        source: str,
        edits: list[SymbolEdit],
    ) -> tuple[str, list[str]]:
        """
        Returns:

            updated_source,
            modified_symbols
        """
        raise NotImplementedError

    # ==============================================================
    # Tree-sitter helpers
    # ==============================================================

    @staticmethod
    def node_text(
        source: str,
        node: Node,
    ) -> str:

        text = (
            source.encode("utf-8")[
                node.start_byte:node.end_byte
            ]
            .decode("utf-8")
        )

        return BaseParser.normalize(text)

    @staticmethod
    def normalize(
        text: str,
    ) -> str:

        lines = []

        previous_blank = False

        for line in text.splitlines():

            line = line.rstrip()

            if not line.strip():

                if previous_blank:
                    continue

                previous_blank = True
                lines.append("")

                continue

            previous_blank = False

            indent = (
                len(line)
                - len(line.lstrip(" \t"))
            )

            body = re.sub(
                r"[ \t]+",
                " ",
                line[indent:],
            )

            lines.append(
                (" " * indent) + body
            )

        return "\n".join(lines).strip()

    @staticmethod
    def start_line(
        node: Node,
    ) -> int:

        return node.start_point[0] + 1

    @staticmethod
    def end_line(
        node: Node,
    ) -> int:

        return node.end_point[0] + 1