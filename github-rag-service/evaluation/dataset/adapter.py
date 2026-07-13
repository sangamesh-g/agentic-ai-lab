import math

from evaluation.dataset.schemas import (
    EvaluationSample,
)


class DatasetAdapter:

    def adapt(
        self,
        rows,
    ) -> list[EvaluationSample]:

        samples: list[
            EvaluationSample
        ] = []

        for row in rows:

            samples.append(

                EvaluationSample(

                    id=int(row["id"]),

                    repository=str(
                        row["repository"]
                    ),

                    question=str(
                        row["question"]
                    ),

                    reference_answer=str(
                        row["reference_answer"]
                    ),

                    reference_chunks=self._split(
                        row.get(
                            "reference_chunks",
                        )
                    ),

                    reference_symbols=self._split(
                        row.get(
                            "reference_symbols",
                        )
                    ),

                    expected_files=self._split(
                        row.get(
                            "expected_files",
                        )
                    ),

                    difficulty=str(
                        row["difficulty"]
                    ),

                    category=str(
                        row["category"]
                    ),

                    reasoning_type=str(
                        row["reasoning_type"]
                    ),

                    requires_multi_hop=self._bool(
                        row.get(
                            "requires_multi_hop",
                        )
                    ),

                    notes=self._optional(
                        row.get("notes")
                    ),

                )

            )

        return samples

    def _split(
        self,
        value,
    ) -> list[str]:

        if value is None:
            return []

        if (
            isinstance(value, float)
            and math.isnan(value)
        ):
            return []

        value = str(value).strip()

        if not value:
            return []

        return [

            item.strip()

            for item in value.split(",")

            if item.strip()

        ]

    def _bool(
        self,
        value,
    ) -> bool:

        if value is None:
            return False

        if (
            isinstance(value, float)
            and math.isnan(value)
        ):
            return False

        value = (
            str(value)
            .strip()
            .lower()
        )

        return value in {

            "true",

            "1",

            "yes",

            "y",

        }

    def _optional(
        self,
        value,
    ) -> str | None:

        if value is None:
            return None

        if (
            isinstance(value, float)
            and math.isnan(value)
        ):
            return None

        value = str(value).strip()

        return value or None