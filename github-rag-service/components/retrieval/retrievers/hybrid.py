from components.retrieval.fusion.reciprocal_rank import (
    ReciprocalRankFusion,
)

from components.retrieval.retrievers.base import (
    BaseRetriever,
)

from components.retrieval.retrievers.dense import (
    DenseRetriever,
)

from components.retrieval.retrievers.sparse import (
    SparseRetriever,
)

from components.retrieval.retrievers.symbol import (
    SymbolRetriever,
)

from components.retrieval.schemas import (
    RetrievalRequest,
    SearchResult,
)
from sqlalchemy.ext.asyncio import AsyncSession

class HybridRetriever(BaseRetriever):

    def __init__(
        self,
        db: AsyncSession,
    ):

        self.dense_retriever = DenseRetriever(db)
        self.sparse_retriever = SparseRetriever(db)
        self.symbol_retriever = SymbolRetriever(db)

        self.fusion = ReciprocalRankFusion()

    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:

        dense_results = await (
            self.dense_retriever.retrieve(
                request
            )
        )

        sparse_results = await (
            self.sparse_retriever.retrieve(
                request
            )
        )

        symbol_results = await (
            self.symbol_retriever.retrieve(
                request
            )
        )

        results = self.fusion.fuse(
            dense_results,
            sparse_results,
            symbol_results,
            top_k=request.top_k,
        )

        return results