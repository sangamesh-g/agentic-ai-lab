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
        return self.parser.parse(
            bytes(code, "utf-8")
        )

    def _node_text(
        self,
        node,
        code: str,
    ) -> str:

        return code[
            node.start_byte:
            node.end_byte
        ]

    # return name of the identifier child node, if exists
    def _extract_identifier(
        self,
        node,
        code: str,
    ) -> str | None:

        for child in node.children:

            if child.type == "identifier":

                return self._node_text(
                    child,
                    code,
                )

        return None

    def extract_chunks(
        self,
        code: str,
    ) -> list[ParsedChunk]:

        tree = self.parse(code)

        root = tree.root_node

        chunks: list[ParsedChunk] = []

        module_parts: list[str] = []

        for node in root.children:

            #
            # Imports
            #
            if node.type in (
                "import_statement",
                "import_from_statement",
            ):

                module_parts.append(
                    self._node_text(
                        node,
                        code,
                    )
                )

                continue

            #
            # Global assignments
            #
            if node.type == "expression_statement":

                module_parts.append(
                    self._node_text(
                        node,
                        code,
                    )
                )

                continue

            #
            # Functions
            #
            if node.type == "function_definition":

                symbol_name = (
                    self._extract_identifier(
                        node,
                        code,
                    )
                )

                chunks.append(
                    ParsedChunk(
                        chunk_type="function",
                        symbol_name=symbol_name,
                        parent_symbol=None,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        content=self._node_text(
                            node,
                            code,
                        ),
                    )
                )

                continue

            #
            # Classes
            #
            if node.type == "class_definition":

                class_name = (
                    self._extract_identifier(
                        node,
                        code,
                    )
                )

                class_metadata = []

                body = None

                for child in node.children:

                    if child.type == "block":

                        body = child

                        break

                #
                # Extract class-level assignments
                #
                if body:

                    for item in body.children:

                        #
                        # methods
                        #
                        if item.type == "function_definition":

                            method_name = (
                                self._extract_identifier(
                                    item,
                                    code,
                                )
                            )

                            chunks.append(
                                ParsedChunk(
                                    chunk_type="method",
                                    symbol_name=method_name,
                                    parent_symbol=class_name,
                                    start_line=item.start_point[0] + 1,
                                    end_line=item.end_point[0] + 1,
                                    content=self._node_text(
                                        item,
                                        code,
                                    ),
                                )
                            )

                            continue

                        #
                        # assignments
                        #
                        class_metadata.append(
                            self._node_text(
                                item,
                                code,
                            )
                        )

                chunks.append(
                    ParsedChunk(
                        chunk_type="class",
                        symbol_name=class_name,
                        parent_symbol=None,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        content="\n".join(
                            class_metadata
                        ),
                    )
                )

        #
        # Module chunk
        #
        if module_parts:

            chunks.insert(
                0,
                ParsedChunk(
                    chunk_type="module",
                    symbol_name="__module__",
                    parent_symbol=None,
                    start_line=1,
                    end_line=1,
                    content="\n".join(
                        module_parts
                    ),
                ),
            )

        return chunks