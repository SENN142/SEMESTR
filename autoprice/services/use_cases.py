import logging
import math
import re

from autoprice.domain.entities import CarData, DomainError, Prediction, User, validate_car
from autoprice.domain.ports import Passwords, Predictions, PriceModel, Users

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, users: Users, passwords: Passwords) -> None:
        self.users = users
        self.passwords = passwords

    def register(self, username: str, password: str) -> User:
        username = username.strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{3,32}", username):
            raise DomainError("Логин: 3–32 латинских буквы, цифры или подчёркивания")
        if not 8 <= len(password) <= 128:
            raise DomainError("Пароль должен содержать от 8 до 128 символов")
        if self.users.get_by_name(username) is not None:
            raise DomainError("Такой логин уже занят")
        user = self.users.create(username, self.passwords.hash(password))
        logger.info("User registered: id=%s", user.id)
        return user

    def login(self, username: str, password: str) -> User:
        user = self.users.get_by_name(username.strip().lower())
        if user is None or not self.passwords.verify(user.hashed_password, password):
            raise DomainError("Неверный логин или пароль")
        logger.info("User signed in: id=%s", user.id)
        return user


class PredictionService:
    def __init__(self, model: PriceModel, predictions: Predictions) -> None:
        self.model = model
        self.predictions = predictions

    def estimate(self, user_id: int, car: CarData) -> float:
        validate_car(car)
        price = self.model.predict(car)
        if not math.isfinite(price) or price <= 0:
            raise RuntimeError("Invalid prediction")
        self.predictions.save(user_id, car, price)
        logger.info("Prediction saved: user_id=%s", user_id)
        return price

    def history(self, user_id: int) -> list[Prediction]:
        return self.predictions.history(user_id)
