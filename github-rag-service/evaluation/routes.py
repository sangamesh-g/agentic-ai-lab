from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db

from api.deps import get_current_user
from schemas.auth import UserContext

from core.state import state

from evaluation.dataset.loader import DatasetLoader
from evaluation.dataset.adapter import DatasetAdapter
from evaluation.dataset.validators import DatasetValidator
from evaluation.runner import EvaluationRunner

from pipelines.hybrid.pipeline import HybridPipeline


router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"],
)


@router.post("/hybrid")
async def evaluate_hybrid(

    db: AsyncSession = Depends(get_db),

    current_user: UserContext = Depends(
        get_current_user,
    ),

):

    #
    # Optional:
    # Restrict to admins.
    #
    if not current_user.is_superuser:

        return {
            "detail": "Not authorized."
        }

    loader = DatasetLoader()

    adapter = DatasetAdapter()

    validator = DatasetValidator()

    dataframe = loader.load(
        "evaluation/dataset/RAGAS_Evaluation_Dataset_350.xlsx",
    )

    samples = adapter.adapt(
        dataframe.to_dict("records"),
    )

    validator.validate(
        samples,
    )

    pipeline = HybridPipeline(

        db=db,

        model=state.cross_encoder_model,

        llm_service=state.llm,

        client=state.qdrant,

        embedding_model=state.embedding_model,

    )

    runner = EvaluationRunner(
        pipeline,
    )

    results = await runner.run_dataset(
        samples,
    )

    return {
        "evaluated": len(results),
        "results": results,
    }