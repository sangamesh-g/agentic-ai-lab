from tree_sitter import Node

from domain.parsing.base import BaseParser
from domain.parsing.models import (
    ChunkType,
    ParsedChunk,
    ParsedSymbol,
    SymbolType,
)


class PythonParser(BaseParser):

    def __init__(
        self,
        parser,
    ):
        self._parser = parser

    def parse(
        self,
        code: str,
    ) -> tuple[list[ParsedChunk], list[ParsedSymbol]]:

        tree = self._parser.parse(
            code.encode("utf-8")
        )

        root = tree.root_node

        self._code = code
        self._chunks: list[ParsedChunk] = []
        self._symbols: list[ParsedSymbol] = []
        self._module_parts: list[str] = []
        self._global_parts: list[str] = []
        self._module_start_line: int | None = None
        self._module_end_line: int | None = None
        self._global_start_line: int | None = None
        self._global_end_line: int | None = None

        for node in root.children:
            self._dispatch(node)

        self._build_module_chunk()
        self._build_global_chunk()

        return (
            self._chunks,
            self._symbols,
        )

    def _dispatch(
        self,
        node: Node,
    ) -> None:
        if node.type == "comment":
            return

        if node.type == "decorated_definition":
            definition = (
                self._decorated_definition(
                    node
                )
            )
            if definition is None:
                return

            if definition.type == "class_definition":
                self._handle_class(
                    node,
                )
                return

            if definition.type in (
                "function_definition",
                "async_function_definition",
            ):
                self._handle_function(
                    node,
                )
                return

        if node.type in (
            "import_statement",
            "import_from_statement",
        ):
            self._handle_import(node)
            return

        if node.type == "expression_statement":
            self._handle_expression(node)
            return

        if node.type in (
            "function_definition",
            "async_function_definition",
        ):
            self._handle_function(node)
            return

        if node.type == "class_definition":
            self._handle_class(node)
            return
        
    def _handle_import(
        self,
        node: Node,
    ) -> None:
        text = self.node_text(
            self._code,
            node,
        )
        self._add_module_part(node, text)
        self._symbols.append(
            ParsedSymbol(
                name=text,
                type=SymbolType.IMPORT,
                qualified_name=text,
                chunk_id="__module__",
                start_line=self.start_line(node),
                end_line=self.end_line(node),
            )
        )

    def _handle_expression(
        self,
        node: Node,
    ) -> None:
        text = self.node_text(
            self._code,
            node,
        )

        if self._is_module_metadata(node):
            self._add_module_part(node, text)

        if not self._is_assignment_statement(node):
            return

        self._add_global_part(node, text)

        for name in self._assignment_names(node):
            self._symbols.append(
                ParsedSymbol(
                    name=name,
                    type=(
                        SymbolType.GLOBAL_CONSTANT
                        if name.isupper()
                        else SymbolType.GLOBAL_VARIABLE
                    ),
                    qualified_name=name,
                    chunk_id="__global__",
                    start_line=self.start_line(node),
                    end_line=self.end_line(node),
                )
            )

    def _handle_function(
        self,
        node: Node,
    ) -> None:
        name = self._definition_name(node)
        if name is None:
            return

        self._chunks.append(
            ParsedChunk(
                chunk_type=ChunkType.FUNCTION,
                qualified_name=name,
                start_line=self.start_line(node),
                end_line=self.end_line(node),
                content=self.node_text(
                    self._code,
                    node,
                ),
            )
        )
        self._symbols.append(
            ParsedSymbol(
                name=name,
                type=SymbolType.FUNCTION,
                qualified_name=name,
                chunk_id=name,
                start_line=self.start_line(node),
                end_line=self.end_line(node),
            )
        )

    def _handle_class(
        self,
        node: Node,
    ) -> None:
        name = self._definition_name(node)
        body = self._class_body(node)

        if name is None or body is None:
            return

        class_parts: list[str] = []

        # Include decorators + class declaration
        header = (
            self._code.encode("utf-8")[node.start_byte:body.start_byte]
            .decode("utf-8")
            .rstrip()
        )
        class_parts.append(
            self.normalize(header)
        )

        self._symbols.append(
            ParsedSymbol(
                name=name,
                type=SymbolType.CLASS,
                qualified_name=name,
                chunk_id=name,
                start_line=self.start_line(node),
                end_line=self.end_line(node),
            )
        )

        for child in body.children:
            if child.type == "comment":
                continue

            if child.type == "decorated_definition":
                definition = self._decorated_definition(
                    child
                )
                if (
                    definition is not None
                    and definition.type in (
                        "function_definition",
                        "async_function_definition",
                    )
                ):
                    self._handle_method(
                        class_name=name,
                        node=child,
                    )
                    continue

            if child.type in (
                "function_definition",
                "async_function_definition",
            ):
                self._handle_method(
                    class_name=name,
                    node=child,
                )
                continue

            class_parts.append(
                self.node_text(
                    self._code,
                    child,
                )
            )

            if self._is_assignment_statement(child):
                for variable_name in self._assignment_names(
                    child
                ):
                    qualified_name = (
                        f"{name}.{variable_name}"
                    )
                    self._symbols.append(
                        ParsedSymbol(
                            name=variable_name,
                            type=SymbolType.CLASS_VARIABLE,
                            qualified_name=qualified_name,
                            chunk_id=name,
                            start_line=self.start_line(child),
                            end_line=self.end_line(child),
                        )
                    )

        self._chunks.append(
            ParsedChunk(
                chunk_type=ChunkType.CLASS,
                qualified_name=name,
                start_line=self.start_line(node),
                end_line=self.end_line(node),
                content="\n".join(class_parts),
            )
        )

    def _handle_method(
        self,
        *,
        class_name: str,
        node: Node,
    ) -> None:
        method_name = self._definition_name(node)
        if method_name is None:
            return

        qualified_name = (
            f"{class_name}.{method_name}"
        )
        self._chunks.append(
            ParsedChunk(
                chunk_type=ChunkType.METHOD,
                qualified_name=qualified_name,
                start_line=self.start_line(node),
                end_line=self.end_line(node),
                content=self.node_text(
                    self._code,
                    node,
                ),
            )
        )
        self._symbols.append(
            ParsedSymbol(
                name=method_name,
                type=SymbolType.METHOD,
                qualified_name=qualified_name,
                chunk_id=qualified_name,
                start_line=self.start_line(node),
                end_line=self.end_line(node),
            )
        )

    def _build_module_chunk(
        self,
    ) -> None:
        content = "\n".join(
            self._module_parts
        )
        self._chunks.insert(
            0,
            ParsedChunk(
                chunk_type=ChunkType.MODULE,
                qualified_name="__module__",
                start_line=(
                    self._module_start_line or 1
                ),
                end_line=(
                    self._module_end_line or 1
                ),
                content=content,
            )
        )
        self._symbols.insert(
            0,
            ParsedSymbol(
                name="__module__",
                type=SymbolType.MODULE,
                qualified_name="__module__",
                chunk_id="__module__",
                start_line=(
                    self._module_start_line or 1
                ),
                end_line=(
                    self._module_end_line or 1
                ),
            )
        )

    def _build_global_chunk(
        self,
    ) -> None:
        if not self._global_parts:
            return

        insert_index = 1 if self._chunks else 0
        self._chunks.insert(
            insert_index,
            ParsedChunk(
                chunk_type=ChunkType.GLOBAL,
                qualified_name="__global__",
                start_line=(
                    self._global_start_line or 1
                ),
                end_line=(
                    self._global_end_line or 1
                ),
                content="\n".join(
                    self._global_parts
                ),
            )
        )

    def _add_module_part(
        self,
        node: Node,
        text: str,
    ) -> None:
        self._module_parts.append(text)

        if self._module_start_line is None:
            self._module_start_line = (
                self.start_line(node)
            )

        self._module_end_line = self.end_line(
            node
        )

    def _add_global_part(
        self,
        node: Node,
        text: str,
    ) -> None:
        self._global_parts.append(text)

        if self._global_start_line is None:
            self._global_start_line = (
                self.start_line(node)
            )

        self._global_end_line = self.end_line(
            node
        )

    def _definition_name(
        self,
        node: Node,
    ) -> str | None:
        target = node
        if node.type == "decorated_definition":
            target = self._decorated_definition(
                node
            )
            if target is None:
                return None

        name_node = target.child_by_field_name(
            "name"
        )
        if name_node is None:
            return None

        return self.node_text(
            self._code,
            name_node,
        )

    def _class_body(
        self,
        node: Node,
    ) -> Node | None:
        target = node
        if node.type == "decorated_definition":
            target = self._decorated_definition(
                node
            )
            if target is None:
                return None

        return target.child_by_field_name(
            "body"
        )

    def _decorated_definition(
        self,
        node: Node,
    ) -> Node | None:
        return node.child_by_field_name("definition")

    def _is_module_metadata(
        self,
        node: Node,
    ) -> bool:
        if self._is_assignment_statement(node):
            return True

        for child in node.children:
            if child.type == "string":
                return True

        return False

    def _is_assignment_statement(
        self,
        node: Node,
    ) -> bool:
        return any(
            child.type in (
                "assignment",
                "augmented_assignment",
                "annotated_assignment",
            )
            for child in node.children
        )

    def _assignment_names(
        self,
        node: Node,
    ) -> list[str]:
        names: list[str] = []

        for child in node.children:
            if child.type in (
                "assignment",
                "augmented_assignment",
                "annotated_assignment",
            ):
                names.extend(
                    self._target_names(child)
                )

        return list(
            dict.fromkeys(names)
        )

    def _target_names(
        self,
        node: Node,
    ) -> list[str]:
        names: list[str] = []

        if node.type == "identifier":
            return [
                self.node_text(
                    self._code,
                    node,
                )
            ]

        if node.type == "attribute":
            return []

        for child in node.children:
            if child.type == "=":
                break

            names.extend(
                self._target_names(child)
            )

        return names
