"""Runs the API against a real PostgreSQL database, whose contents are erased.

Set TEST_DATABASE_URL to a dedicated database with "test" in its name, e.g.
postgresql+asyncpg://postgres:password@localhost:5432/fintrack_test
"""
import os
from itertools import count

import pytest
from sqlalchemy.engine import make_url

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    pytest.exit("Set TEST_DATABASE_URL to run the tests.", returncode=2)
if "test" not in (make_url(TEST_DATABASE_URL).database or ""):
    pytest.exit('The test database must have "test" in its name.', returncode=2)

# Must happen before the app is imported, because it reads settings on import.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["SECRET_KEY"] = "only-used-by-the-automated-tests-0123456789"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.database.database import engine  # noqa: E402
from main import app  # noqa: E402

_numbers = count(1)


@pytest.fixture(scope="session")
def client():
    async def reset():
        async with engine.begin() as connection:
            await connection.execute(text("DROP SCHEMA public CASCADE"))
            await connection.execute(text("CREATE SCHEMA public"))
        await engine.dispose()

    import asyncio

    asyncio.run(reset())

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def run_sql(client):
    """Run SQL directly, for states the API cannot create."""
    async def execute(statement, parameters):
        async with engine.begin() as connection:
            await connection.execute(text(statement), parameters)

    return lambda statement, **parameters: client.portal.call(execute, statement, parameters)


class Account:
    """A logged-in user with shortcuts for common requests."""

    def __init__(self, client, name):
        self.client = client
        self.email = f"{name}@example.com"
        self.password = "password1"
        response = client.post(
            "/api/auth/register",
            json={"username": name, "email": self.email, "password": self.password},
        )
        assert response.status_code == 201, response.text
        self.id = response.json()["id"]
        token = client.post(
            "/api/auth/login", json={"email": self.email, "password": self.password}
        ).json()["access_token"]
        self.headers = {"Authorization": f"Bearer {token}"}

    def request(self, method, path, **kwargs):
        return self.client.request(method, path, headers=self.headers, **kwargs)

    def wallet(self, name, balance=0):
        wallet_id = self.request("POST", "/api/wallet/", json={"name": name}).json()["id"]
        if balance:
            assert self.income(wallet_id, balance).status_code == 201
        return wallet_id

    def category(self, name="Food"):
        payload = {"name": name, "icon": "Tag", "color": "red"}
        return self.request("POST", "/api/category/", json=payload).json()["id"]

    def income(self, wallet_id, amount):
        payload = {"wallet_id": wallet_id, "amount": amount, "transaction_type": "income"}
        return self.request("POST", "/api/transaction/", json=payload)

    def expense(self, wallet_id, amount, category_id):
        payload = {
            "wallet_id": wallet_id,
            "amount": amount,
            "transaction_type": "expense",
            "category_id": category_id,
        }
        return self.request("POST", "/api/transaction/", json=payload)

    def transfer(self, source, destination, amount):
        payload = {
            "source_wallet_id": source,
            "destination_wallet_id": destination,
            "amount": amount,
        }
        return self.request("POST", "/api/transaction/transfer", json=payload)

    def balance(self, wallet_id):
        return self.request("GET", f"/api/wallet/{wallet_id}").json()["balance"]


@pytest.fixture
def new_user(client):
    return lambda: Account(client, f"user{next(_numbers)}")


@pytest.fixture
def user(new_user):
    return new_user()
