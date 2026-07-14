import time

from evaluation.schemas import (
    EvaluationResult,
)

from evaluation.dataset.schemas import (
    EvaluationSample,
)

from pipelines.hybrid.pipeline import (
    HybridPipeline,
)


class EvaluationRunner:

    def __init__(
        self,
        pipeline: HybridPipeline,
    ):

        self.pipeline = pipeline

    async def run(
        self,
        sample: EvaluationSample,
    ) -> EvaluationResult:

        start = time.perf_counter()

        result = await self.pipeline.run(

            question=sample.question,

            repository_id=1,   # later map repository name → id

        )

        latency = (
            time.perf_counter()
            - start
        )

        return EvaluationResult(

            sample=sample,

            answer=result.answer,

            retrieved_context=[

                chunk.content

                for chunk in result.context.chunks

            ],

            latency_seconds=latency,

        )

    async def run_dataset(
        self,
        samples: list[EvaluationSample],
    ) -> list[EvaluationResult]:

        results = []

        for sample in samples:

            results.append(
                await self.run(sample)
            )

        return results