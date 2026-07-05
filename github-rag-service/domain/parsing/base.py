from abc import ABC, abstractmethod

from tree_sitter import Node

from domain.parsing.models import (
    ParsedChunk,
    ParsedSymbol,
)


class BaseParser(ABC):

    @abstractmethod
    def parse(
        self,
        code: str,
    ) -> tuple[list[ParsedChunk], list[ParsedSymbol]]:
        raise NotImplementedError

    @staticmethod
    def node_text(
        source: str,
        node: Node,
    ) -> str:
        return source[
            node.start_byte:node.end_byte
        ]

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
