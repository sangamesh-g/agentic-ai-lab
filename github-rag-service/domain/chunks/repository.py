from sqlalchemy import delete
from sqlalchemy import select,case,or_
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession

from db.models.ingestion.chunk import Chunk,ChunkType
from db.models.ingestion.document import Document


class ChunkRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def create(
        self,
        chunk: Chunk,
    ) -> Chunk:

        self.db.add(chunk)

        await self.db.flush()

        await self.db.refresh(chunk)

        return chunk

    async def bulk_create(
        self,
        chunks: list[Chunk],
    ) -> list[Chunk]:

        if not chunks:
            return []

        self.db.add_all(chunks)

        await self.db.flush()

        return chunks

    async def delete_document_chunks(
        self,
        document_id: int,
    ):

        await self.db.execute(
            delete(Chunk).where(
                Chunk.document_id == document_id
            )
        )

        await self.db.flush()

    async def get_by_id(
        self,
        chunk_id: int,
    ) -> Chunk | None:

        result = await self.db.execute(
            select(Chunk).where(
                Chunk.id == chunk_id
            )
        )

        return result.scalar_one_or_none()

    async def get_document_chunks_with_path(
        self,
        document_id: int,
    ):

        result = await self.db.execute(

            select(
                Chunk,
                Document.file_path,
            )
            .join(
                Document,
                Chunk.document_id == Document.id,
            )
            .where(
                Chunk.document_id == document_id
            )
            .order_by(
                Chunk.chunk_index,
            )

        )

        return result.all()

    async def get_documents_chunks(
        self,
        document_ids: list[int],
    ):

        if not document_ids:
            return []

        result = await self.db.execute(

            select(
                Chunk,
                Document.file_path,
            )
            .join(
                Document,
                Chunk.document_id == Document.id,
            )
            .where(
                Chunk.document_id.in_(
                    document_ids
                )
            )
            .order_by(
                Chunk.document_id,
                Chunk.chunk_index,
            )

        )

        return result.all()

    async def get_repository_chunks(
        self,
        repository_id: int,
    ):

        result = await self.db.execute(

            select(
                Chunk,
                Document.file_path,
            )
            .join(
                Document,
                Chunk.document_id == Document.id,
            )
            .where(
                Chunk.repository_id == repository_id
            )
            .order_by(
                Chunk.document_id,
                Chunk.chunk_index,
            )

        )

        return result.all()

    async def get_chunk_by_symbol(
        self,
        symbol_name: str,
        parent_qualified_name: str | None = None,
    ) -> Chunk | None:

        query = select(Chunk).where(
            Chunk.symbol_name == symbol_name
        )

        if parent_qualified_name:

            query = query.where(
                Chunk.parent_qualified_name
                == parent_qualified_name
            )

        result = await self.db.execute(
            query
        )

        return result.scalar_one_or_none()
    
    async def get_chunks_by_ids(
        self,
        chunk_ids: list[int],
    ) -> list[tuple[Chunk, str]]:
        """
        Returns chunks together with their document file path.

        The order matches the incoming chunk_ids so retrieval ranking
        produced by Qdrant is preserved.
        """

        if not chunk_ids:
            return []

        order = case(
            *(
                (Chunk.id == chunk_id, index)
                for index, chunk_id in enumerate(chunk_ids)
            ),
            else_=len(chunk_ids),
        )

        result = await self.db.execute(
            select(
                Chunk,
                Document.file_path,
            )
            .join(
                Document,
                Chunk.document_id == Document.id,
            )
            .where(
                Chunk.id.in_(chunk_ids),
            )
            .order_by(order)
        )

        return result.all()

    async def get_chunk_contents(
        self,
        chunk_ids: list[int],
    ) -> dict[int, str]:
        """
        Returns chunk contents keyed by chunk id while preserving
        efficient single-query retrieval.
        """

        if not chunk_ids:
            return {}

        result = await self.db.execute(
            select(
                Chunk.id,
                Chunk.content,
            ).where(
                Chunk.id.in_(chunk_ids)
            )
        )

        return {
            chunk_id: content
            for chunk_id, content in result.all()
        }

# this makes 1 query per class chunk....multiple query for 1 request
    
    async def get_classes_methods(
        self,
        document_id: int,
        class_names: list[str],
    ) -> dict[str, list[Chunk]]:

        if not class_names:
            return {}

        statement = (
            select(Chunk)
            .where(
                Chunk.document_id == document_id,
                Chunk.chunk_type == ChunkType.METHOD,
                or_(
                    *[
                        Chunk.qualified_name.like(
                            f"{name}.%"
                        )
                        for name in class_names
                    ]
                ),
            )
            .order_by(
                Chunk.start_line,
            )
        )

        result = await self.db.execute(
            statement,
        )

        grouped: dict[
            str,
            list[Chunk],
        ] = defaultdict(list)

        for chunk in result.scalars():

            #
            # UserService.login
            # ↓
            # UserService
            #
            parent = chunk.qualified_name.rsplit(
                ".",
                1,
            )[0]

            grouped[parent].append(
                chunk,
            )

        return grouped