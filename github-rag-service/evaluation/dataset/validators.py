from evaluation.dataset.schemas import (
    EvaluationSample,
)


class DatasetValidator:

    def validate(
        self,
        samples: list[EvaluationSample],
    ) -> None:

        ids = set()

        for sample in samples:

            if sample.id in ids:

                raise ValueError(
                    f"Duplicate id: {sample.id}"
                )

            ids.add(sample.id)

            if not sample.question:

                raise ValueError(
                    f"Missing question for {sample.id}"
                )

            if not sample.reference_answer:

                raise ValueError(
                    f"Missing reference answer for {sample.id}"
                )