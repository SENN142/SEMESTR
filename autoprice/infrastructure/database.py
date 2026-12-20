from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import cast

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, create_engine, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from autoprice.domain.entities import CarData, DomainError, LegacyCarData, Prediction, User


class Base(DeclarativeBase):
    pass


class UserRow(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PredictionRow(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    input_data: Mapped[dict[str, object]] = mapped_column(JSON)
    prediction: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


def make_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True)


class Repository:
    def __init__(self, engine: Engine) -> None:
        self.sessions = sessionmaker(engine, expire_on_commit=False)

    @contextmanager
    def session(self) -> Iterator[Session]:
        with self.sessions() as session:
            with session.begin():
                yield session

    def get_by_name(self, username: str) -> User | None:
        with self.session() as session:
            row = session.scalar(select(UserRow).where(UserRow.username == username))
            return User(row.id, row.username, row.hashed_password) if row else None

    def create(self, username: str, hashed_password: str) -> User:
        try:
            with self.session() as session:
                row = UserRow(username=username, hashed_password=hashed_password)
                session.add(row)
                session.flush()
                return User(row.id, row.username, row.hashed_password)
        except IntegrityError as exc:
            raise DomainError("Такой логин уже занят") from exc

    def save(self, user_id: int, car: CarData, price: float) -> None:
        with self.session() as session:
            session.add(PredictionRow(user_id=user_id, input_data=dict(car), prediction=price))

    def history(self, user_id: int) -> list[Prediction]:
        with self.session() as session:
            rows = session.scalars(
                select(PredictionRow)
                .where(PredictionRow.user_id == user_id)
                .order_by(PredictionRow.created_at.desc(), PredictionRow.id.desc())
            )
            return [
                Prediction(
                    row.user_id,
                    cast(CarData | LegacyCarData, row.input_data),
                    row.prediction,
                    row.created_at,
                )
                for row in rows
            ]
