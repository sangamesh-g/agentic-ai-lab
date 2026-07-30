from abc import ABC, abstractmethod

from components.tools.code.schemas import SymbolInfo,SymbolEdit


class BaseCodeParser(ABC):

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