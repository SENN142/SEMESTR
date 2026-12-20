import httpx
from werkzeug.security import check_password_hash, generate_password_hash

from autoprice.domain.entities import CarData


class WerkzeugPasswords:
    def hash(self, password: str) -> str:
        return generate_password_hash(password)

    def verify(self, hashed: str, password: str) -> bool:
        return check_password_hash(hashed, password)


class HttpPriceModel:
    def __init__(self, url: str) -> None:
        self.url = url.rstrip("/")

    def predict(self, car: CarData) -> float:
        try:
            response = httpx.post(f"{self.url}/predict", json=dict(car), timeout=10)
            response.raise_for_status()
            result = response.json()
            if result.get("currency") != "GBP":
                raise RuntimeError("Unexpected prediction currency")
            return float(result["prediction"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise RuntimeError("ML-сервис недоступен") from exc
