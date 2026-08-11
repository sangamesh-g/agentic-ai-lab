from tree_sitter import Node

from domain.parsing.parsers.base import BaseParser
from domain.parsing.models import (
    ChunkType,
    ParsedChunk,
    ParsedSymbol,
    SymbolType,
)

from components.tools.code.schemas import (
    SymbolEdit,
    SymbolInfo,
    SymbolOperation,
    SymbolType,
)
from domain.parsing.parsers.schemas import EditOperation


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

    # ---------------------------------------------------------------
    # editing/reading parser
    # --------------------------------------------------------------

    def list_symbols(
        self,
        source: str,
    ) -> list[SymbolInfo]:

        tree = self._parser.parse(
            source.encode("utf-8"),
        )

        results = [
            SymbolInfo(
                qualified_name="__module__",
                symbol_type=SymbolType.MODULE,
                start_byte=0,
                end_byte=len(source),
                body_start_byte=0,
                body_end_byte=len(source),
                start_line=1,
                end_line=len(source.splitlines()),
                source=source,
                indentation="",
            )
        ]

        self._walk(
            source=source,
            node=tree.root_node,
            prefix="",
            results=results,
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


    def edit_symbols(
        self,
        source: str,
        edits: list[SymbolEdit],
    ) -> tuple[str, list[str]]:

        lookup = self._build_lookup(source)

        operations: list[EditOperation] = []

        for edit in edits:

            if edit.operation == SymbolOperation.REPLACE:

                operations.append(
                    self._replace_operation(
                        lookup,
                        edit,
                    )
                )

            elif edit.operation == SymbolOperation.DELETE:

                operations.append(
                    self._delete_operation(
                        lookup,
                        edit,
                    )
                )

            elif edit.operation == SymbolOperation.APPEND_CHILD:

                operations.append(
                    self._append_child_operation(
                        source,
                        lookup,
                        edit,
                    )
                )

            elif edit.operation == SymbolOperation.INSERT_BEFORE:

                operations.append(
                    self._insert_before_operation(
                        source,
                        lookup,
                        edit,
                    )
                )

            else:

                raise NotImplementedError(
                    f"{edit.operation} is not implemented."
                )

        operations.sort(
            key=lambda op: op.start_byte,
            reverse=True,
        )

        updated = source

        modified: list[str] = []

        for operation in operations:

            updated = (
                updated[:operation.start_byte]
                + operation.replacement
                + updated[operation.end_byte:]
            )

            modified.append(
                operation.qualified_name,
            )

        self._validate(updated)

        return updated, modified


    def _walk(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        for child in node.named_children:

            if child.type == "class_definition":

                self._visit_class(
                    source,
                    child,
                    prefix,
                    results,
                )

            elif child.type == "function_definition":

                self._visit_function(
                    source,
                    child,
                    prefix,
                    results,
                )

            elif child.type == "assignment":

                self._visit_global(
                    source,
                    child,
                    prefix,
                    results,
                )


    def _visit_class(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        name_node = node.child_by_field_name(
            "name",
        )

        if name_node is None:
            return

        name = source[
            name_node.start_byte:name_node.end_byte
        ]

        qualified = (
            f"{prefix}.{name}"
            if prefix
            else name
        )

        body = node.child_by_field_name("body")

        results.append(
            self._create_symbol(
            source,
            node,
            qualified,
            SymbolType.CLASS,
            body,
        )
    )

        body = node.child_by_field_name("body")

        if body is not None:
            self._walk(
                source,
                body,
                qualified,
                results,
            )

    def _visit_function(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        name_node = node.child_by_field_name(
            "name",
        )

        if name_node is None:
            return

        name = source[
            name_node.start_byte:name_node.end_byte
        ]

        qualified = (
            f"{prefix}.{name}"
            if prefix
            else name
        )

        symbol_type = (
            SymbolType.METHOD
            if prefix
            else SymbolType.FUNCTION
        )

        results.append(
            self._create_symbol(
                source,
                node,
                qualified,
                symbol_type,
            )
        )

    def _visit_global(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        if prefix:
            return

        left = node.child_by_field_name(
            "left",
        )

        if left is None:
            return

        if left.type != "identifier":
            return

        name = source[
            left.start_byte:left.end_byte
        ]

        results.append(
            self._create_symbol(
                source,
                node,
                name,
                SymbolType.GLOBAL,
            )
        )

    def _create_symbol(
        self,
        source: str,
        node: Node,
        qualified_name: str,
        symbol_type: SymbolType,
        body: Node | None = None,
    ) -> SymbolInfo:

        return SymbolInfo(
            qualified_name=qualified_name,
            symbol_type=symbol_type,
            start_byte=node.start_byte,
            end_byte=node.end_byte,
            body_start_byte=body.start_byte if body else None,
            body_end_byte=body.end_byte if body else None,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            source=source[node.start_byte:node.end_byte],
        )

    def _validate(
        self,
        source: str,
    ) -> None:

        tree = self._parser.parse(
            source.encode("utf-8"),
        )

        if tree.root_node.has_error:
            raise ValueError(
                "Generated code contains syntax errors."
            )

    def _build_lookup(
        self,
        source: str,
    ) -> dict[str, SymbolInfo]:

        return {
            symbol.qualified_name: symbol
            for symbol in self.list_symbols(source)
        }

    def _get_symbol(
        self,
        lookup: dict[str, SymbolInfo],
        qualified_name: str,
    ) -> SymbolInfo:

        symbol = lookup.get(
            qualified_name,
        )

        if symbol is None:
            raise ValueError(
                f"Unknown symbol '{qualified_name}'."
            )

        return symbol

    def _replace_operation(
        self,
        lookup: dict[str, SymbolInfo],
        edit: SymbolEdit,
    ) -> EditOperation:

        symbol = self._get_symbol(
            lookup,
            edit.qualified_name,
        )

        code = edit.code or ""

        if not code:
            raise ValueError(
                "REPLACE requires code."
            )

        return EditOperation(
            start_byte=symbol.start_byte,
            end_byte=symbol.end_byte,
            replacement=edit.code,
            qualified_name=symbol.qualified_name,
        )

    def _delete_operation(
        self,
        lookup: dict[str, SymbolInfo],
        edit: SymbolEdit,
    ) -> EditOperation:

        symbol = self._get_symbol(
            lookup,
            edit.qualified_name,
        )

        return EditOperation(
            start_byte=symbol.start_byte,
            end_byte=symbol.end_byte,
            replacement="",
            qualified_name=symbol.qualified_name,
        )

    def _child_append_offset(
        self,
        source: str,
        symbol: SymbolInfo,
    ) -> int:

        if symbol.symbol_type == SymbolType.MODULE:
            return symbol.body_end_byte

        if symbol.body_end_byte is None:
            raise ValueError(
                "Symbol has no body."
            )

        return symbol.body_end_byte



    # APPEND_CHILD("__module__") appends a top-level class/function/constant.
    def _append_child_operation(
        self,
        source: str,
        lookup: dict[str, SymbolInfo],
        edit: SymbolEdit,
    ) -> EditOperation:

        symbol = self._get_symbol(
            lookup,
            edit.qualified_name,
        )

        if symbol.symbol_type not in (
            SymbolType.MODULE,
            SymbolType.CLASS,
        ):
            raise ValueError(
                "APPEND_CHILD only supports module or class symbols."
            )

        code = edit.code or ""

        if not code:
            raise ValueError(
                "APPEND_CHILD requires code."
            )

        start = self._child_append_offset(
            source,
            symbol,
        )

        return EditOperation(
            start_byte=start,
            end_byte=start,
            replacement="\n\n" + code.strip(),
            qualified_name=symbol.qualified_name,
        )


    def _insert_before_operation(
        self,
        source: str,
        lookup: dict[str, SymbolInfo],
        edit: SymbolEdit,
    ) -> EditOperation:

        symbol = self._get_symbol(
            lookup,
            edit.qualified_name,
        )

        code = edit.code or ""

        if not code:
            raise ValueError(
                "INSERT_BEFORE requires code."
            )

        start = self._declaration_start(
            source,
            symbol,
        )

        return EditOperation(
            start_byte=start,
            end_byte=start,
            replacement=code + "\n\n",
            qualified_name=symbol.qualified_name,
        )

    def _declaration_start(
        self,
        source: str,
        symbol: SymbolInfo,
    ) -> int:

        return symbol.start_byte

    