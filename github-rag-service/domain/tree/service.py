from sqlalchemy.ext.asyncio import AsyncSession

from db.models import RepositoryTree
from domain.tree.repository import RepositoryTreeRepository
from domain.tree.utils import generate_tree


class RepositoryTreeService:
    def __init__(self, db: AsyncSession):
        self.repository = RepositoryTreeRepository(db)

    async def get_tree(
        self,
        repository_id: int | None = None,
        clone_path: str | None = None,
    ) -> RepositoryTree | None:
        if repository_id is not None:
            tree = await self.repository.get_by_clone_path(
                repository_id
            )

        if tree is not None:
            return tree

        if repository_id is None:
            raise ValueError(
                "Either repository_id or clone_path tree doesn't exist."
            )
        
        return await self.repository.get_by_repository_id(
            repository_id
        )

    def get_tree_string(
        self,
        clone_path: str,
    ) -> str:
        return generate_tree(clone_path)

    async def generate_and_save_tree(
        self,
        repository_id: int,
        clone_path: str,
    ) -> RepositoryTree:
        tree_text = self.get_tree_string(clone_path)

        return await self.repository.upsert(
            repository_id=repository_id,
            clone_path=clone_path,
            tree_text=tree_text,
        )