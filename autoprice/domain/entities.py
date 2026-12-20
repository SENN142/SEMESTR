from dataclasses import dataclass
from datetime import datetime
from typing import TypedDict

from autoprice.domain.catalog import VEHICLES


class CarData(TypedDict):
    vehicle: str
    fuel_type: str
    transmission: str
    year: int
    mileage_km: int
    engine_size: float


class LegacyCarData(TypedDict):
    make: str
    fuel_type: str
    body_style: str
    drive_wheels: str
    engine_size: int
    horsepower: int


@dataclass(frozen=True)
class User:
    id: int
    username: str
    hashed_password: str


@dataclass(frozen=True)
class Prediction:
    user_id: int
    input_data: CarData | LegacyCarData
    prediction: float
    created_at: datetime


class DomainError(ValueError):
    pass


FUELS = {
    "Petrol": "Бензин",
    "Diesel": "Дизель",
    "Hybrid": "Гибрид",
    "Electric": "Электро",
    "Other": "Другое",
}
TRANSMISSIONS = {
    "Manual": "Механическая",
    "Automatic": "Автоматическая",
    "Semi-Auto": "Полуавтоматическая",
    "Other": "Другая",
}


def validate_car(car: CarData) -> None:
    if car["vehicle"] not in VEHICLES:
        raise DomainError("Неизвестная марка или модель")
    if car["fuel_type"] not in FUELS or car["transmission"] not in TRANSMISSIONS:
        raise DomainError("Неверный тип топлива или коробки передач")
    if not 2000 <= car["year"] <= 2020 or not 0 <= car["mileage_km"] <= 520000:
        raise DomainError("Год выпуска или пробег выходят за границы датасета")
    if not 0 <= car["engine_size"] <= 6.6:
        raise DomainError("Объём двигателя выходит за границы датасета")
