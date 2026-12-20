import logging
import os
from typing import cast

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, session, url_for
from flask.typing import ResponseReturnValue
from flask_wtf.csrf import CSRFProtect

from autoprice.domain.entities import FUELS, TRANSMISSIONS, CarData, DomainError
from autoprice.domain.ports import PriceModel
from autoprice.infrastructure.adapters import HttpPriceModel, WerkzeugPasswords
from autoprice.infrastructure.database import Repository, make_engine
from autoprice.services.use_cases import AuthService, PredictionService
from autoprice.web.forms import AuthForm, CarForm, LogoutForm

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def create_app(
    database_url: str | None = None,
    secret_key: str | None = None,
    model: PriceModel | None = None,
) -> Flask:
    load_dotenv()
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secret_key or os.environ["SECRET_KEY"],
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE") == "1",
    )
    CSRFProtect(app)
    repository = Repository(make_engine(database_url or os.environ["DATABASE_URL"]))
    auth = AuthService(repository, WerkzeugPasswords())
    predictions = PredictionService(
        model or HttpPriceModel(os.getenv("ML_API_URL", "http://127.0.0.1:8000")),
        repository,
    )

    @app.context_processor
    def common() -> dict[str, object]:
        return {"logout_form": LogoutForm(), "fuels": FUELS, "transmissions": TRANSMISSIONS}

    @app.route("/register", methods=["GET", "POST"])
    def register() -> ResponseReturnValue:
        if "user_id" in session:
            return redirect(url_for("index"))
        form = AuthForm()
        if form.validate_on_submit():
            try:
                auth.register(str(form.username.data), str(form.password.data))
                flash("Аккаунт создан. Войди в систему.", "success")
                return redirect(url_for("login"))
            except DomainError as exc:
                flash(str(exc), "danger")
        return render_template("auth.html", form=form, mode="register")

    @app.route("/login", methods=["GET", "POST"])
    def login() -> ResponseReturnValue:
        if "user_id" in session:
            return redirect(url_for("index"))
        form = AuthForm()
        if form.validate_on_submit():
            try:
                user = auth.login(str(form.username.data), str(form.password.data))
                session.clear()
                session["user_id"] = user.id
                session["username"] = user.username
                return redirect(url_for("index"))
            except DomainError as exc:
                flash(str(exc), "danger")
        return render_template("auth.html", form=form, mode="login")

    @app.post("/logout")
    def logout() -> ResponseReturnValue:
        session.clear()
        flash("Ты вышел из аккаунта.", "success")
        return redirect(url_for("login"))

    @app.route("/", methods=["GET", "POST"])
    def index() -> ResponseReturnValue:
        if "user_id" not in session:
            return redirect(url_for("login"))
        form = CarForm()
        price = None
        if form.validate_on_submit():
            car = cast(
                CarData,
                {
                    "vehicle": form.vehicle.data,
                    "fuel_type": form.fuel_type.data,
                    "transmission": form.transmission.data,
                    "year": form.year.data,
                    "engine_size": form.engine_size.data,
                    "mileage_km": form.mileage_km.data,
                },
            )
            try:
                price = predictions.estimate(int(session["user_id"]), car)
                flash("Прогноз сохранён в истории.", "success")
            except DomainError as exc:
                flash(str(exc), "danger")
            except RuntimeError:
                logger.exception("Prediction request failed")
                flash("Не удалось получить прогноз. Попробуй позже.", "danger")
        return render_template("index.html", form=form, price=price)

    @app.get("/history")
    def history() -> ResponseReturnValue:
        if "user_id" not in session:
            return redirect(url_for("login"))
        return render_template("history.html", items=predictions.history(int(session["user_id"])))

    return app
