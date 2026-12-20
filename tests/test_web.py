import re
from pathlib import Path

from flask.testing import FlaskClient
from sqlalchemy.orm import Session

from autoprice.infrastructure.database import Base, PredictionRow, make_engine
from autoprice.web.main import create_app
from tests.test_services import FixedModel, car


def token(client: FlaskClient, path: str) -> str:
    html = client.get(path).get_data(as_text=True)
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    assert match
    return match.group(1)


def register_and_login(client: FlaskClient, name: str) -> None:
    credentials = {"username": name, "password": "test-password"}
    response = client.post(
        "/register", data=dict(credentials, csrf_token=token(client, "/register"))
    )
    assert response.status_code == 302
    response = client.post("/login", data=dict(credentials, csrf_token=token(client, "/login")))
    assert response.status_code == 302


def test_web_flow_and_separate_history(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    engine = make_engine(url)
    Base.metadata.create_all(engine)
    engine.dispose()
    app = create_app(url, "test-secret", FixedModel())
    app.config["TESTING"] = True
    alice = app.test_client()
    bob = app.test_client()
    assert alice.get("/history").status_code == 302
    assert alice.get("/").status_code == 302
    assert alice.post("/login", data={"username": "alice"}).status_code == 400
    register_and_login(alice, "alice")
    register_and_login(bob, "bob")
    payload = dict(car(), csrf_token=token(alice, "/"))
    result = alice.post("/", data=payload)
    assert result.status_code == 200
    assert "£8,000.00" in result.get_data(as_text=True)
    assert "£8,000.00" in alice.get("/history").get_data(as_text=True)
    assert "£8,000.00" not in bob.get("/history").get_data(as_text=True)
    assert alice.post("/logout", data={"csrf_token": token(alice, "/")}).status_code == 302
    assert alice.get("/history").status_code == 302


def test_legacy_history_currency(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'legacy.sqlite'}"
    engine = make_engine(url)
    Base.metadata.create_all(engine)
    app = create_app(url, "test-secret", FixedModel())
    app.config["TESTING"] = True
    client = app.test_client()
    register_and_login(client, "alice")
    with Session(engine) as db:
        db.add(
            PredictionRow(
                user_id=1,
                input_data={
                    "make": "toyota",
                    "fuel_type": "gas",
                    "body_style": "sedan",
                    "drive_wheels": "fwd",
                    "engine_size": 110,
                    "horsepower": 90,
                },
                prediction=10000.0,
            )
        )
        db.commit()
    assert client.post("/", data=dict(car(), csrf_token=token(client, "/"))).status_code == 200
    history = client.get("/history").get_data(as_text=True)
    assert "$10,000.00" in history and "USD" in history
    assert "£8,000.00" in history and "GBP" in history
    engine.dispose()
