"""Run live integration smoke test against an isolated, migrated database."""

import os
import re
import secrets
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager

import httpx

API = "http://127.0.0.1:18080"
WEB = "http://127.0.0.1:15000"


@contextmanager
def process(args: list[str], check_url: str) -> Iterator[None]:
    server = subprocess.Popen([sys.executable, "-m", *args])
    try:
        for _ in range(60):
            if server.poll() is not None:
                raise RuntimeError("Server exited during startup")
            try:
                if httpx.get(check_url, timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.25)
        else:
            raise RuntimeError("Server did not start")
        yield
    finally:
        server.terminate()
        server.wait(timeout=15)


def csrf(client: httpx.Client, path: str) -> str:
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', client.get(path).text)
    assert match
    return match.group(1)


def main() -> None:
    if "DATABASE_URL" not in os.environ:
        raise RuntimeError("Set DATABASE_URL to a dedicated test database, migrated to head")
    os.environ["ML_API_URL"] = API
    os.environ["SECRET_KEY"] = secrets.token_hex(32)
    with (
        process(
            ["uvicorn", "autoprice.api.main:app_factory", "--factory", "--port", "18080"],
            f"{API}/health",
        ),
        process(
            ["flask", "--app", "autoprice.web.main:create_app", "run", "--port", "15000"],
            f"{WEB}/login",
        ),
    ):
        with httpx.Client(base_url=WEB, follow_redirects=True) as client:
            assert client.get("/history").url.path == "/login"
            username = "smoke_" + secrets.token_hex(4)
            credentials = {"username": username, "password": secrets.token_hex(12)}
            assert (
                client.post(
                    "/register", data=dict(credentials, csrf_token=csrf(client, "/register"))
                ).status_code
                == 200
            )
            assert (
                client.post(
                    "/login", data=dict(credentials, csrf_token=csrf(client, "/login"))
                ).url.path
                == "/"
            )
            payload = {
                "vehicle": "Toyota Yaris",
                "fuel_type": "Petrol",
                "transmission": "Manual",
                "year": "2018",
                "engine_size": "1.5",
                "mileage_km": "70000",
            }
            direct = httpx.post(
                f"{API}/predict", json=dict(payload, engine_size=1.5, mileage_km=70000, year=2018)
            )
            direct.raise_for_status()
            price = float(direct.json()["prediction"])
            expected = f"£{price:,.2f}"
            result = client.post("/", data=dict(payload, csrf_token=csrf(client, "/")))
            assert expected in result.text
            assert expected in client.get("/history").text
            client.post("/logout", data={"csrf_token": csrf(client, "/history")})
            assert client.get("/history").url.path == "/login"
            print(f"LIVE SMOKE OK: {price:.2f} GBP, registration, login, predict, history, logout")


if __name__ == "__main__":
    main()
