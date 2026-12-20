import logging
import os
from pathlib import Path
from typing import Annotated, Any, cast

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from autoprice.domain.entities import CarData, DomainError, validate_car
from autoprice.domain.ports import PriceModel
from autoprice.infrastructure.model import TrainedModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


class CarRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    vehicle: str
    fuel_type: str
    transmission: str
    year: Annotated[int, Field(ge=2000, le=2020)]
    engine_size: Annotated[float, Field(ge=0, le=6.6)]
    mileage_km: Annotated[int, Field(ge=0, le=520000)]


class PriceResponse(BaseModel):
    prediction: float
    currency: str = "GBP"


def create_api(model: PriceModel, info: dict[str, Any]) -> FastAPI:
    app = FastAPI(title="AutoPrice ML API", version="2.0.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/model-info")
    def model_info() -> dict[str, Any]:
        return info

    @app.post("/predict", response_model=PriceResponse)
    def predict(payload: CarRequest) -> PriceResponse:
        car = cast(CarData, payload.model_dump())
        try:
            validate_car(car)
            price = model.predict(car)
        except DomainError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            logger.exception("Prediction failed")
            raise HTTPException(status_code=500, detail="Prediction failed") from exc
        logger.info("Prediction completed")
        return PriceResponse(prediction=price)

    return app


def app_factory() -> FastAPI:
    model = TrainedModel(Path(os.environ.get("MODEL_DIR", "artifacts")))
    logger.info("Model loaded")
    return create_api(model, model.info)
