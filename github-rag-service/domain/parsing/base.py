from abc import ABC, abstractmethod

from tree_sitter import Node

from domain.parsing.models import (
    ParsedChunk,
    ParsedSymbol,
)
import re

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
        text = (
            source.encode("utf-8")[node.start_byte:node.end_byte]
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
            # Keep indentation, remove trailing whitespace
            line = line.rstrip()

            # Collapse multiple blank lines into one
            if not line.strip():
                if previous_blank:
                    continue

                previous_blank = True
                lines.append("")
                continue

            previous_blank = False

            # Collapse repeated spaces/tabs inside a line,
            # but preserve leading indentation.
            indent = len(line) - len(line.lstrip(" \t"))
            body = re.sub(r"[ \t]+", " ", line[indent:])

            lines.append((" " * indent) + body)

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
