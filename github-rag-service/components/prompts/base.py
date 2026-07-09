from abc import ABC, abstractmethod


class BasePromptBuilder(ABC):

    @abstractmethod
    def build(self, **kwargs) -> list[dict[str, str]]:
        raise NotImplementedError