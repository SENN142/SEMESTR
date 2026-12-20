import asyncio
from pathlib import Path

import httpx

from autoprice.api.main import create_api
from autoprice.infrastructure.model import TrainedModel
from tests.test_services import car


def test_real_model_api() -> None:
    async def scenario() -> None:
        model = TrainedModel(Path("artifacts"))
        transport = httpx.ASGITransport(app=create_api(model, model.info))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            assert (await client.get("/health")).json() == {"status": "ok"}
            info = (await client.get("/model-info")).json()
            assert info["name"] == "RandomForestRegressor"
            assert "mae" in info["metrics"]
            result = await client.post("/predict", json=car())
            assert result.status_code == 200
            assert result.json()["prediction"] > 0
            assert result.json()["currency"] == "GBP"
            assert (await client.post("/predict", json={})).status_code == 422
            assert (
                await client.post("/predict", json=dict(car(), vehicle="unknown"))
            ).status_code == 422
            assert (await client.post("/predict", json=dict(car(), year=2025))).status_code == 422
            assert (
                await client.post("/predict", json=dict(car(), engine_size="1.5"))
            ).status_code == 422

    asyncio.run(scenario())
