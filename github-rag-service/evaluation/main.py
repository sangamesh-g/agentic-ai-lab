import asyncio

from evaluation.dataset.loader import DatasetLoader
from evaluation.dataset.adapter import DatasetAdapter
from evaluation.dataset.validators import DatasetValidator
from evaluation.runner import EvaluationRunner
from pipelines.hybrid.pipeline import HybridPipeline
from core.state import state
from db.session import get_db


async def main():

    loader = DatasetLoader()
    adapter = DatasetAdapter()
    validator = DatasetValidator()

    df = loader.load("dataset.xlsx")

    samples = adapter.adapt(
        df.to_dict("records")
    )

    validator.validate(samples)

    pipeline=HybridPipeline(db=get_db(),model=state.cross_encoder_model,client=state.client,llm_service=state.llm_service,embedding_model=state.embedding_model),

    runner = EvaluationRunner(
        pipeline,
    )

    results = await runner.run_dataset(
        samples[:5],
    )

    print(results)




if __name__ == "__main__":

    asyncio.run(
        main()
    )

# results = await asyncio.gather(

#     *[
#         runner.run(sample)
#         for sample in samples
#     ]

# )