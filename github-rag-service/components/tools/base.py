from abc import ABC, abstractmethod


class BaseTool(ABC):
    @abstractmethod
    async def execute(
        self,
        *args,
        **kwargs,
    ):
        """
        Execute the tool.
        """
        raise NotImplementedError
