from sqlalchemy import select,func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.ingestion.repository import Repository
from db.models.ingestion.document import Document
from domain.embeddings.repository import EmbeddingRepository
from core.state import state
class RepositoryRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def create(
        self,
        repository: Repository,
    ) -> Repository:

        self.db.add(repository)

        await self.db.commit()

        await self.db.refresh(repository)
        # 👉 "Go back to the database and reload this object with the latest values."
        return repository

    async def save(
        self,
        repository: Repository,
    ) -> Repository:

        await self.db.flush()

        await self.db.refresh(repository)

        return repository

    async def get_by_id(
        self,
        repository_id: int,
    ) -> Repository | None:

        result = await self.db.execute(
            select(Repository).where(
                Repository.id == repository_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_user_and_repo_url(
        self,
        user_id: str,
        repo_url: str,
    ) -> Repository | None:

        result = await self.db.execute(
            select(Repository).where(
                Repository.user_id == user_id,
                Repository.repo_url == repo_url,
            )
        )

        return result.scalar_one_or_none()

    async def list_by_user(
        self,
        user_id: str,
    ) -> list[Repository]:

        result = await self.db.execute(
            select(Repository)
            .where(Repository.user_id == user_id)
            .order_by(Repository.created_at.desc())
        )

        return list(result.scalars().all())
    
    async def delete(
        self,
        repository: Repository,
    ):

        await self.db.delete(repository)

        await self.db.flush()

        await state.cache.invalidate_repository(
            repository.id,
        )

    
    async def exists_for_user(
        self,
        *,
        repository_id: int,
        user_id: str,
    ) -> bool:

        result = await self.db.execute(

            select(Repository.id)

            .where(
                Repository.id == repository_id,
                Repository.user_id == user_id,
            )

            .limit(1)

        )

        return result.scalar_one_or_none() is not None

    async def delete_documents(
        self,
        repository_id: int,
    ):

        await self.db.execute(
            delete(Document).where(Document.repository_id == repository_id)
        )
        await self.db.commit()

        await state.cache.invalidate_repository(
            repository_id,
        )