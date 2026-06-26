from tree_sitter import Language
from tree_sitter import Parser

from tree_sitter_python import language

from domain.parsing.schemas import (
    ParsedChunk,
    ParsedSymbol,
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

    def _build_signature(
        self,
        node,
        code: str,
    ) -> str | None:

        for child in node.children:

            if child.type == "parameters":

                return (
                    f"{self._extract_identifier(node, code)}"
                    f"{self._node_text(child, code)}"
                )

        return None

    def extract_chunks_and_symbols(
        self,
        code: str,
    ):

        tree = self.parse(code)

        root = tree.root_node

        chunks: list[ParsedChunk] = []

        symbols: list[ParsedSymbol] = []

        module_parts: list[str] = []

        #
        # MODULE LEVEL
        #
        for node in root.children:

            #
            # IMPORTS
            #
            if node.type in (
                "import_statement",
                "import_from_statement",
            ):

                import_text = self._node_text(
                    node,
                    code,
                )

                module_parts.append(
                    import_text
                )

                symbols.append(
                    ParsedSymbol(
                        symbol_name=import_text,
                        symbol_type="IMPORT",
                        parent_symbol=None,
                        parent_qualified_name=None,
                        qualified_name=import_text,
                        signature=None,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                    )
                )

                continue

            #
            # GLOBAL VARIABLES
            #
            if node.type == "expression_statement":

                text = self._node_text(
                    node,
                    code,
                )

                module_parts.append(text)

                continue

            #
            # FUNCTIONS
            #
            if node.type == (
                "function_definition",
                "async_function_definition",
            ):

                function_name = (
                    self._extract_identifier(
                        node,
                        code,
                    )
                )

                chunks.append(
                    ParsedChunk(
                        chunk_type="function",
                        symbol_name=function_name,
                        parent_qualified_name=None,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        content=self._node_text(
                            node,
                            code,
                        ),
                    )
                )

                symbols.append(
                    ParsedSymbol(
                        symbol_name=function_name,
                        symbol_type="FUNCTION",
                        parent_symbol=None,
                        parent_qualified_name=None,
                        qualified_name=function_name,
                        signature=self._build_signature(
                            node,
                            code,
                        ),
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                    )
                )

                continue

            #
            # CLASSES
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

                symbols.append(
                    ParsedSymbol(
                        symbol_name=class_name,
                        symbol_type="CLASS",
                        parent_symbol=None,
                        parent_qualified_name=None,
                        qualified_name=class_name,
                        signature=None,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                    )
                )

                if body:

                    for item in body.children:

                        #
                        # METHODS
                        #
                        if item.type == (
                            "function_definition",
                            "async_function_definition",
                        ):

                            method_name = (
                                self._extract_identifier(
                                    item,
                                    code,
                                )
                            )

                            qualified_name = (
                                f"{class_name}.{method_name}"
                            )

                            chunks.append(
                                ParsedChunk(
                                    chunk_type="method",
                                    symbol_name=method_name,
                                    parent_qualified_name=class_name,
                                    start_line=item.start_point[0] + 1,
                                    end_line=item.end_point[0] + 1,
                                    content=self._node_text(
                                        item,
                                        code,
                                    ),
                                )
                            )

                            symbols.append(
                                ParsedSymbol(
                                    symbol_name=method_name,
                                    symbol_type="METHOD",
                                    parent_symbol=class_name,
                                    parent_qualified_name=class_name,
                                    qualified_name=qualified_name,
                                    signature=self._build_signature(
                                        item,
                                        code,
                                    ),
                                    start_line=item.start_point[0] + 1,
                                    end_line=item.end_point[0] + 1,
                                )
                            )

                            continue

                        #
                        # CLASS VARIABLES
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
                        parent_qualified_name=None,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        content="\n".join(
                            class_metadata
                        ),
                    )
                )

        #
        # MODULE CHUNK
        #
        if module_parts:

            chunks.insert(
                0,
                ParsedChunk(
                    chunk_type="module",
                    symbol_name="__module__",
                    parent_qualified_name=None,
                    start_line=1,
                    end_line=1,
                    content="\n".join(
                        module_parts
                    ),
                )
            )

        return (
            chunks,
            symbols,
        )