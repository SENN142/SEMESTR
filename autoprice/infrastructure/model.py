import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from autoprice.domain.entities import CarData, validate_car


class TrainedModel:
    def __init__(self, directory: Path) -> None:
        self.pipeline = joblib.load(directory / "model.joblib")
        self.info: dict[str, Any] = json.loads((directory / "model-info.json").read_text())

    def predict(self, car: CarData) -> float:
        validate_car(car)
        return round(float(self.pipeline.predict(pd.DataFrame([dict(car)]))[0]), 2)
