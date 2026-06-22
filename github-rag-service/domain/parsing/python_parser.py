from tree_sitter import Language
from tree_sitter import Parser

from tree_sitter_python import language

from domains.parsing.schemas import (
    ParsedChunk,
)


class PythonParser:

    def __init__(self):

        self.parser = Parser()

        self.parser.language = Language(
            language()
        )

    def parse(
        self,
        code: str,
    ):

        tree = self.parser.parse(
            bytes(code, "utf-8")
        )

        return tree

    def extract_chunks(
        self,
        code: str,
    ) -> list[ParsedChunk]:

        tree = self.parse(code)

        root = tree.root_node

        chunks = []

        for node in root.children:

            if node.type not in (
                "class_definition",
                "function_definition",
            ):
                continue

            start_line = (
                node.start_point[0] + 1
            )

            end_line = (
                node.end_point[0] + 1
            )

            content = code[
                node.start_byte:
                node.end_byte
            ]

            symbol_name = None

            for child in node.children:

                if child.type == "identifier":

                    symbol_name = code[
                        child.start_byte:
                        child.end_byte
                    ]

                    break

            chunk_type = (
                "class"
                if node.type
                == "class_definition"
                else "function"
            )

            chunks.append(
                ParsedChunk(
                    chunk_type=chunk_type,
                    symbol_name=symbol_name,
                    start_line=start_line,
                    end_line=end_line,
                    content=content,
                )
            )

        return chunks