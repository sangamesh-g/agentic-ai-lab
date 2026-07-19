import asyncio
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
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from utils.measure import measure_time

def print_results(
    name: str,
    results: list[SearchResult],
):

    print(f"\n{name}")

    for rank, result in enumerate(results, 1):

        print(
            f"{rank:2d}. {result.debug_string()}"
        )

class HybridRetriever(BaseRetriever):

    def __init__(
        self,
        db: AsyncSession,
        client: QdrantClient,
        embedding_model: SentenceTransformer,
    ):

        self.dense_retriever = DenseRetriever(db,client,embedding_model)
        self.sparse_retriever = SparseRetriever(db)
        self.symbol_retriever = SymbolRetriever(db)

        self.fusion = ReciprocalRankFusion()


    @measure_time("HybridRetriever.retrieve")
    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:
# send different query to different retrivers
        async with asyncio.TaskGroup() as tg: 
            # Don't use TaskGroup unless you have a more complex workflow.

            dense_task = tg.create_task(
                self.dense_retriever.retrieve(request)
            )

            sparse_task = tg.create_task(
                self.sparse_retriever.retrieve(request)
            )

            symbol_task = tg.create_task(
                self.symbol_retriever.retrieve(request)
            )


        print_results(
            "Dense",
            dense_task.result(),
        )

        print_results(
            "Sparse",
            sparse_task.result(),
        )

        print_results(
            "Symbol",
            symbol_task.result(),
        )

        results = self.fusion.fuse(
            dense_task.result(),
            sparse_task.result(),
            symbol_task.result(),
            top_k=request.top_k,
        )

        return results