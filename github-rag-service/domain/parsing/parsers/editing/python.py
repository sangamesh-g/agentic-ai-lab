from tree_sitter import Node

from domain.parsing.parsers.editing.base import BaseCodeParser
from components.tools.code.schemas import (
    SymbolEdit,
    SymbolInfo,
    SymbolOperation,
    SymbolType,
)
from domain.parsing.parsers.editing.schemas import EditOperation
from textwrap import indent,dedent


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

    