from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import RepositoryTree


class RepositoryTreeRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_repository_id(
        self,
        repository_id: int,
    ) -> RepositoryTree | None:
        result = await self.db.execute(
            select(RepositoryTree).where(
                RepositoryTree.repository_id == repository_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_clone_path(
        self,
        clone_path: str,
    ) -> RepositoryTree | None:
        result = await self.db.execute(
            select(RepositoryTree).where(
                RepositoryTree.clone_path == clone_path
            )
        )

        return result.scalar_one_or_none()

    async def create(
        self,
        repository_id: int,
        clone_path: str,
        tree_text: str,
    ) -> RepositoryTree:
        tree = RepositoryTree(
            repository_id=repository_id,
            clone_path=clone_path,
            tree_text=tree_text,
        )

        self.db.add(tree)
        await self.db.flush()

        return tree

    async def update(
        self,
        tree: RepositoryTree,
        clone_path: str | None,
        tree_text: str,
    ) -> RepositoryTree:
        if clone_path is not None:
            tree.clone_path = clone_path

        tree.tree_text = tree_text

        await self.db.flush()

        return tree

    async def upsert(
        self,
        repository_id: int,
        clone_path: str,
        tree_text: str,
    ) -> RepositoryTree:
        tree = await self.get_by_repository_id(repository_id)

        if tree is None:
            return await self.create(
                repository_id=repository_id,
                clone_path=clone_path,
                tree_text=tree_text,
            )

        return await self.update(
            tree=tree,
            clone_path=clone_path,
            tree_text=tree_text,
        )