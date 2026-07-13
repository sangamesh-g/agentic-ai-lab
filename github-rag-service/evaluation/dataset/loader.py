from pathlib import Path

import pandas as pd


class DatasetLoader:

    def load(
        self,
        path: str | Path,
    ) -> pd.DataFrame:

        path = Path(path)

        suffix = path.suffix.lower()

        if suffix == ".xlsx":

            return pd.read_excel(path)

        if suffix == ".csv":

            return pd.read_csv(path)

        raise ValueError(
            f"Unsupported dataset format: {suffix}"
        )