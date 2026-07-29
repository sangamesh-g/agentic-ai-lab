from abc import ABC, abstractmethod

from components.tools.code.schemas import SymbolInfo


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