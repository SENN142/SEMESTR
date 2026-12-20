from datetime import UTC, datetime

import pytest

from autoprice.domain.entities import CarData, DomainError, Prediction, User
from autoprice.infrastructure.adapters import WerkzeugPasswords
from autoprice.services.use_cases import AuthService, PredictionService


def car() -> CarData:
    return {
        "vehicle": "Toyota Yaris",
        "fuel_type": "Petrol",
        "transmission": "Manual",
        "year": 2018,
        "engine_size": 1.5,
        "mileage_km": 70000,
    }


class MemoryRepo:
    def __init__(self) -> None:
        self.users: dict[str, User] = {}
        self.items: list[Prediction] = []

    def get_by_name(self, username: str) -> User | None:
        return self.users.get(username)

    def create(self, username: str, hashed_password: str) -> User:
        user = User(len(self.users) + 1, username, hashed_password)
        self.users[username] = user
        return user

    def save(self, user_id: int, car: CarData, price: float) -> None:
        self.items.append(Prediction(user_id, car, price, datetime.now(UTC)))

    def history(self, user_id: int) -> list[Prediction]:
        return [item for item in self.items if item.user_id == user_id]


class FixedModel:
    def predict(self, car: CarData) -> float:
        return 8000.0


def test_registration_and_login() -> None:
    service = AuthService(MemoryRepo(), WerkzeugPasswords())
    user = service.register("Student", "test-password")
    assert user.username == "student"
    assert user.hashed_password != "test-password"
    assert service.login("student", "test-password") == user
    with pytest.raises(DomainError):
        service.login("student", "wrong")
    with pytest.raises(DomainError):
        service.register("student", "test-password")


def test_prediction_history() -> None:
    service = PredictionService(FixedModel(), MemoryRepo())
    assert service.estimate(1, car()) == 8000
    assert len(service.history(1)) == 1
    assert service.history(2) == []


def test_invalid_car() -> None:
    service = PredictionService(FixedModel(), MemoryRepo())
    invalid = car()
    invalid["year"] = 2060
    with pytest.raises(DomainError):
        service.estimate(1, invalid)
    assert service.history(1) == []
