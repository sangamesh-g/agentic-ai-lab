from dataclasses import dataclass
import textwrap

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
)
from domain.parsing.parsers.schemas import EditOperation


@dataclass(slots=True)
class _ParseState:
    code: str
    chunks: list[ParsedChunk]
    symbols: list[ParsedSymbol]
    module_parts: list[str]
    global_parts: list[str]
    module_start_line: int | None = None
    module_end_line: int | None = None
    global_start_line: int | None = None
    global_end_line: int | None = None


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

        state = _ParseState(
            code=code,
            chunks=[],
            symbols=[],
            module_parts=[],
            global_parts=[],
        )

        for node in root.children:
            self._dispatch(
                state,
                node,
            )

        self._build_module_chunk(state)
        self._build_global_chunk(state)

        return (
            state.chunks,
            state.symbols,
        )

    def _dispatch(
        self,
        state: _ParseState,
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
                    state,
                    node,
                )
                return

            if definition.type in (
                "function_definition",
                "async_function_definition",
            ):
                self._handle_function(
                    state,
                    node,
                )
                return

        if node.type in (
            "import_statement",
            "import_from_statement",
        ):
            self._handle_import(
                state,
                node,
            )
            return

        if node.type == "expression_statement":
            self._handle_expression(
                state,
                node,
            )
            return

        if node.type in (
            "function_definition",
            "async_function_definition",
        ):
            self._handle_function(
                state,
                node,
            )
            return

        if node.type == "class_definition":
            self._handle_class(
                state,
                node,
            )
            return
        
    def _handle_import(
        self,
        state: _ParseState,
        node: Node,
    ) -> None:
        text = self.node_text(
            state.code,
            node,
        )
        self._add_module_part(
            state,
            node,
            text,
        )
        state.symbols.append(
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
        state: _ParseState,
        node: Node,
    ) -> None:
        text = self.node_text(
            state.code,
            node,
        )

        if self._is_module_metadata(node):
            self._add_module_part(
                state,
                node,
                text,
            )

        assignments = self._assignment_symbol_entries(
            state.code,
            node,
        )

        if not assignments:
            return

        self._add_global_part(
            state,
            node,
            text,
        )

        for name, symbol_type, qualified_name in assignments:
            state.symbols.append(
                ParsedSymbol(
                    name=name,
                    type=symbol_type,
                    qualified_name=qualified_name,
                    chunk_id="__global__",
                    start_line=self.start_line(node),
                    end_line=self.end_line(node),
                )
            )

    def _handle_function(
        self,
        state: _ParseState,
        node: Node,
    ) -> None:
        name = self._definition_name(
            state.code,
            node,
        )
        if name is None:
            return

        state.chunks.append(
            ParsedChunk(
                chunk_type=ChunkType.FUNCTION,
                qualified_name=name,
                start_line=self.start_line(node),
                end_line=self.end_line(node),
                content=self.node_text(
                    state.code,
                    node,
                ),
            )
        )
        state.symbols.append(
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
        state: _ParseState,
        node: Node,
    ) -> None:
        name = self._definition_name(
            state.code,
            node,
        )
        body = self._class_body(node)

        if name is None or body is None:
            return

        class_parts: list[str] = []

        # Include decorators + class declaration
        header = (
            state.code.encode("utf-8")[node.start_byte:body.start_byte]
            .decode("utf-8")
            .rstrip()
        )
        class_parts.append(
            self.normalize(header)
        )

        state.symbols.append(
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
                        state=state,
                        class_name=name,
                        node=child,
                    )
                    continue

            if child.type in (
                "function_definition",
                "async_function_definition",
            ):
                self._handle_method(
                    state=state,
                    class_name=name,
                    node=child,
                )
                continue

            class_parts.append(
                self.node_text(
                    state.code,
                    child,
                )
            )

            for (
                variable_name,
                symbol_type,
                qualified_name,
            ) in self._assignment_symbol_entries(
                state.code,
                child,
                prefix=name,
            ):
                state.symbols.append(
                    ParsedSymbol(
                        name=variable_name,
                        type=symbol_type,
                        qualified_name=qualified_name,
                        chunk_id=name,
                        start_line=self.start_line(child),
                        end_line=self.end_line(child),
                    )
                )

        state.chunks.append(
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
        state: _ParseState,
        class_name: str,
        node: Node,
    ) -> None:
        method_name = self._definition_name(
            state.code,
            node,
        )
        if method_name is None:
            return

        qualified_name = (
            f"{class_name}.{method_name}"
        )
        state.chunks.append(
            ParsedChunk(
                chunk_type=ChunkType.METHOD,
                qualified_name=qualified_name,
                start_line=self.start_line(node),
                end_line=self.end_line(node),
                content=self.node_text(
                    state.code,
                    node,
                ),
            )
        )
        state.symbols.append(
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
        state: _ParseState,
    ) -> None:
        content = "\n".join(
            state.module_parts
        )
        state.chunks.insert(
            0,
            ParsedChunk(
                chunk_type=ChunkType.MODULE,
                qualified_name="__module__",
                start_line=(
                    state.module_start_line or 1
                ),
                end_line=(
                    state.module_end_line or 1
                ),
                content=content,
            )
        )
        state.symbols.insert(
            0,
            ParsedSymbol(
                name="__module__",
                type=SymbolType.MODULE,
                qualified_name="__module__",
                chunk_id="__module__",
                start_line=(
                    state.module_start_line or 1
                ),
                end_line=(
                    state.module_end_line or 1
                ),
            )
        )

    def _build_global_chunk(
        self,
        state: _ParseState,
    ) -> None:
        if not state.global_parts:
            return

        insert_index = 1 if state.chunks else 0
        state.chunks.insert(
            insert_index,
            ParsedChunk(
                chunk_type=ChunkType.GLOBAL,
                qualified_name="__global__",
                start_line=(
                    state.global_start_line or 1
                ),
                end_line=(
                    state.global_end_line or 1
                ),
                content="\n".join(
                    state.global_parts
                ),
            )
        )

    def _add_module_part(
        self,
        state: _ParseState,
        node: Node,
        text: str,
    ) -> None:
        state.module_parts.append(text)

        if state.module_start_line is None:
            state.module_start_line = (
                self.start_line(node)
            )

        state.module_end_line = self.end_line(
            node
        )

    def _add_global_part(
        self,
        state: _ParseState,
        node: Node,
        text: str,
    ) -> None:
        state.global_parts.append(text)

        if state.global_start_line is None:
            state.global_start_line = (
                self.start_line(node)
            )

        state.global_end_line = self.end_line(
            node
        )

    def _definition_name(
        self,
        source: str,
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
            source,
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

        if node.type != "expression_statement":
            return False

        return any(
            child.type == "string"
            for child in node.named_children
        )

    def _is_assignment_statement(
        self,
        node: Node,
    ) -> bool:
        return bool(
            self._assignment_nodes(node)
        )

    def _assignment_names(
        self,
        source: str,
        node: Node,
    ) -> list[str]:
        names: list[str] = []

        for assignment in self._assignment_nodes(
            node,
        ):
            left = self._assignment_left(
                assignment,
            )
            if left is None:
                continue
            names.extend(
                self._target_names(
                    source,
                    left,
                )
            )

        return list(
            dict.fromkeys(names)
        )

    @staticmethod
    def _assignment_nodes(
        node: Node,
    ) -> list[Node]:

        if node.type in (
            "assignment",
            "augmented_assignment",
            "annotated_assignment",
        ):
            return [node]

        if node.type != "expression_statement":
            return []

        return [
            child
            for child in node.named_children
            if child.type in (
                "assignment",
                "augmented_assignment",
                "annotated_assignment",
            )
        ]

    @staticmethod
    def _assignment_left(
        node: Node,
    ) -> Node | None:

        left = node.child_by_field_name("left")

        if left is not None:
            return left

        return node.child_by_field_name("target")

    def _target_names(
        self,
        source: str,
        node: Node,
    ) -> list[str]:
        names: list[str] = []

        if node.type == "identifier":
            return [
                self.node_text(
                    source,
                    node,
                )
            ]

        if node.type in (
            "attribute",
            "subscript",
        ):
            return []

        for child in node.named_children:
            names.extend(
                self._target_names(
                    source,
                    child,
                )
            )

        return list(
            dict.fromkeys(names)
        )

    def _assignment_symbol_entries(
        self,
        source: str,
        node: Node,
        prefix: str = "",
    ) -> list[
        tuple[
            str,
            SymbolType,
            str,
        ]
    ]:
        entries: list[
            tuple[
                str,
                SymbolType,
                str,
            ]
        ] = []

        for name in self._assignment_names(
            source,
            node,
        ):
            if prefix:
                entries.append(
                    (
                        name,
                        SymbolType.CLASS_VARIABLE,
                        f"{prefix}.{name}",
                    )
                )
                continue

            symbol_type = (
                SymbolType.GLOBAL_CONSTANT
                if name.isupper()
                else SymbolType.GLOBAL_VARIABLE
            )
            entries.append(
                (
                    name,
                    symbol_type,
                    name,
                )
            )

        return entries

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

        source_bytes = source.encode("utf-8")

        results = [
            SymbolInfo(
                qualified_name="__module__",
                symbol_type=SymbolType.MODULE,
                start_byte=0,
                end_byte=len(source_bytes),
                body_start_byte=0,
                body_end_byte=len(source_bytes),
                start_line=1,
                end_line=max(
                    1,
                    len(source.splitlines()),
                ),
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

        if not qualified_names:
            return []

        lookup = {
            symbol.qualified_name: symbol
            for symbol in self.list_symbols(
                source,
            )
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

        if not edits:
            return source, []

        lookup = self._build_lookup(
            source,
        )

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
                    f"{edit.operation} "
                    "is not implemented."
                )

        self._validate_no_overlapping_operations(
            operations,
        )

        operations.sort(
            key=lambda operation: (
                operation.start_byte,
                operation.end_byte,
            ),
            reverse=True,
        )

        source_bytes = source.encode(
            "utf-8",
        )

        modified: list[str] = []

        for operation in operations:

            source_bytes = (
                source_bytes[
                    :operation.start_byte
                ]
                + operation.replacement.encode(
                    "utf-8",
                )
                + source_bytes[
                    operation.end_byte:
                ]
            )

            modified.append(
                operation.qualified_name,
            )

        updated = source_bytes.decode(
            "utf-8",
        )

        self._validate(
            updated,
        )

        return (
            updated,
            list(
                dict.fromkeys(modified)
            ),
        )


    def _walk(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        for child in node.named_children:

            if child.type == "decorated_definition":

                definition = child.child_by_field_name(
                    "definition",
                )

                if definition is None:
                    continue

                if definition.type == "class_definition":

                    self._visit_class(
                        source,
                        child,
                        prefix,
                        results,
                    )

                elif definition.type in (
                    "function_definition",
                    "async_function_definition",
                ):

                    self._visit_function(
                        source,
                        child,
                        prefix,
                        results,
                    )

            elif child.type == "class_definition":

                self._visit_class(
                    source,
                    child,
                    prefix,
                    results,
                )

            elif child.type in (
                "function_definition",
                "async_function_definition",
            ):

                self._visit_function(
                    source,
                    child,
                    prefix,
                    results,
                )

            elif child.type in (
                "expression_statement",
                "assignment",
                "augmented_assignment",
                "annotated_assignment",
            ):

                self._visit_assignment(
                    source,
                    child,
                    prefix,
                    results,
                )

    @staticmethod
    def _node_text(
        source: str,
        node: Node,
    ) -> str:

        source_bytes = source.encode("utf-8")

        return source_bytes[
            node.start_byte:node.end_byte
        ].decode("utf-8")


    def _visit_class(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        definition = node

        if node.type == "decorated_definition":

            definition = node.child_by_field_name(
                "definition",
            )

            if definition is None:
                return

        name_node = definition.child_by_field_name(
            "name",
        )

        if name_node is None:
            return

        name = self._node_text(
            source,
            name_node,
        )

        qualified = (
            f"{prefix}.{name}"
            if prefix
            else name
        )

        body = definition.child_by_field_name(
            "body",
        )

        results.append(
            self._create_symbol(
                source=source,
                node=node,
                qualified_name=qualified,
                symbol_type=SymbolType.CLASS,
                body=body,
            )
        )

        if body is not None:

            self._walk(
                source=source,
                node=body,
                prefix=qualified,
                results=results,
            )

    def _visit_function(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        definition = node

        if node.type == "decorated_definition":

            definition = node.child_by_field_name(
                "definition",
            )

            if definition is None:
                return

        name_node = definition.child_by_field_name(
            "name",
        )

        if name_node is None:
            return

        name = self._node_text(
            source,
            name_node,
        )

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

        body = definition.child_by_field_name(
            "body",
        )

        results.append(
            self._create_symbol(
                source=source,
                node=node,
                qualified_name=qualified,
                symbol_type=symbol_type,
                body=body,
            )
        )

    def _visit_assignment(
        self,
        source: str,
        node: Node,
        prefix: str,
        results: list[SymbolInfo],
    ) -> None:

        assignments = self._assignment_nodes(node)

        for assignment in assignments:

            for (
                _,
                symbol_type,
                qualified_name,
            ) in self._assignment_symbol_entries(
                source,
                assignment,
                prefix=prefix,
            ):

                results.append(
                    self._create_symbol(
                        source=source,
                        node=assignment,
                        qualified_name=qualified_name,
                        symbol_type=symbol_type,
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

            body_start_byte=(
                body.start_byte
                if body is not None
                else None
            ),

            body_end_byte=(
                body.end_byte
                if body is not None
                else None
            ),

            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,

            source=self._node_text(
                source,
                node,
            ),

            indentation=self._indentation(
                source,
                node,
            ),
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

        code = (
            edit.code
            if edit.code is not None
            else ""
        )

        if not code:
            raise ValueError(
                "REPLACE requires non-empty code."
            )

        replacement = self._indent_code(
            code,
            symbol.indentation,
        )

        return EditOperation(
            start_byte=symbol.start_byte,
            end_byte=symbol.end_byte,
            replacement=replacement,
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

            return symbol.body_end_byte or 0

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
                "APPEND_CHILD only supports "
                "module or class symbols."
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

        indentation = (
            ""
            if symbol.symbol_type == SymbolType.MODULE
            else symbol.indentation + "    "
        )

        replacement = self._indent_code(
            code,
            indentation,
        )

        if not replacement:
            raise ValueError(
                "APPEND_CHILD produced empty code."
            )

        if start == 0 and not source:
            separator = ""
        else:
            separator = "\n\n"

        return EditOperation(
            start_byte=start,
            end_byte=start,
            replacement=separator + replacement,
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

        replacement = self._indent_code(
            code,
            symbol.indentation,
        )

        return EditOperation(
            start_byte=start,
            end_byte=start,
            replacement=(
                replacement
                + "\n\n"
            ),
            qualified_name=symbol.qualified_name,
        )

    def _declaration_start(
        self,
        source: str,
        symbol: SymbolInfo,
    ) -> int:

        return symbol.start_byte


    @staticmethod
    def _indentation(
        source: str,
        node: Node,
    ) -> str:

        start_byte = node.start_byte

        source_bytes = source.encode("utf-8")

        line_start = source_bytes.rfind(
            b"\n",
            0,
            start_byte,
        )

        if line_start == -1:
            line_start = 0
        else:
            line_start += 1

        prefix = source_bytes[
            line_start:start_byte
        ].decode("utf-8")

        return prefix

    @staticmethod
    def _indent_code(
        code: str,
        indentation: str,
    ) -> str:

        normalized = textwrap.dedent(
            code,
        ).strip("\n")

        if not normalized:
            return ""

        lines = normalized.splitlines()

        return "\n".join(
            (
                indentation + line
                if line.strip()
                else ""
            )
            for line in lines
        )

    def _validate_no_overlapping_operations(
        self,
        operations: list[EditOperation],
    ) -> None:

        ordered = sorted(
            operations,
            key=lambda op: (
                op.start_byte,
                op.end_byte,
            ),
        )

        previous: EditOperation | None = None

        for operation in ordered:

            if previous is None:
                previous = operation
                continue

            if (
                operation.start_byte
                == previous.start_byte
                and operation.end_byte
                == previous.end_byte
            ):

                raise ValueError(
                    "Duplicate edits detected for "
                    "source range/insertion point: "
                    f"'{previous.qualified_name}' "
                    f"and '{operation.qualified_name}'."
                )

            if (
                operation.start_byte
                < previous.end_byte
            ):

                raise ValueError(
                    "Overlapping edits detected: "
                    f"'{previous.qualified_name}' "
                    f"and '{operation.qualified_name}'."
                )

            previous = operation

