from importlib.metadata import version

import pytest
from fastapi.testclient import TestClient

from europa.api import app

client = TestClient(app)

GENERATE = "/api/v1/topology/generate"
VALIDATE = "/api/v1/topology/validate"


@pytest.fixture
def payload():
    return {
        "parent_cidr": "10.0.0.0/16",
        "subnet_prefix": 24,
        "epoch": 1,
        "roles": ["web", "database"],
    }


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version():
    response = client.get("/version")

    assert response.status_code == 200
    assert response.json()["version"] == version("europa")


def test_validate(payload):
    response = client.post(
        VALIDATE,
        json=payload,
    )

    assert response.status_code == 200
    assert response.json()["valid"] is True
    assert response.json()["capacity"] == 256


def test_generate(payload):
    response = client.post(
        GENERATE,
        json=payload,
    )

    assert response.status_code == 200

    snapshot = response.json()

    assert snapshot["schema_version"] == 1
    assert snapshot["epoch"] == 1
    assert len(snapshot["allocations"]) == 2


def test_deterministic_response(payload):
    first = client.post(GENERATE, json=payload)
    second = client.post(GENERATE, json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()


@pytest.mark.parametrize(
    "field,value",
    [
        ("parent_cidr", "invalid"),
        ("subnet_prefix", 8),
        ("epoch", -1),
        ("epoch", True),
        ("subnet_prefix", "24"),
        ("roles", ["web", "web"]),
        ("roles", []),
    ],
)
def test_invalid_configuration(
    payload,
    field,
    value,
):
    payload[field] = value

    response = client.post(
        GENERATE,
        json=payload,
    )

    assert response.status_code == 422


def test_missing_field(payload):
    del payload["parent_cidr"]

    response = client.post(
        GENERATE,
        json=payload,
    )

    assert response.status_code == 422


def test_unknown_field(payload):
    payload["unexpected"] = True

    response = client.post(
        GENERATE,
        json=payload,
    )

    assert response.status_code == 422


def test_insufficient_capacity(payload):
    payload["parent_cidr"] = "10.0.0.0/24"
    payload["subnet_prefix"] = 25
    payload["roles"] = ["web", "app", "database"]

    response = client.post(
        VALIDATE,
        json=payload,
    )

    assert response.status_code == 422


def test_role_limit(payload):
    payload["roles"] = [f"role-{i}" for i in range(257)]

    response = client.post(
        GENERATE,
        json=payload,
    )

    assert response.status_code == 422
