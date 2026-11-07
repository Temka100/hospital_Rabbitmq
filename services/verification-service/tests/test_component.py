"""Компонентные тесты сервиса «Верификация»: запросы к сервису через его HTTP-API."""
import pytest
from fastapi.testclient import TestClient

from app.main import app

PATIENT = {"full_name": "Сидоров Сергей Сергеевич", "birth_date": "1985-03-02",
           "passport": "4511 654321", "phone": "+79035556677"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # поднимает приложение целиком (lifespan, БД)
        yield c


@pytest.fixture(scope="module")
def patient(client):
    response = client.post("/api/patients", json=PATIENT)
    assert response.status_code == 201
    return response.json()


def test_register_patient(patient):
    assert patient["status"] == "registered"
    assert patient["full_name"] == PATIENT["full_name"]


def test_duplicate_passport_returns_409(client, patient):
    assert client.post("/api/patients", json=PATIENT).status_code == 409


def test_invalid_body_returns_422(client):
    assert client.post("/api/patients", json={"full_name": "X"}).status_code == 422


def test_access_denied_before_policy(client, patient):
    body = client.get(f"/api/patients/{patient['id']}/access").json()
    assert body["allowed"] is False


def test_attach_policy_and_access(client, patient):
    response = client.post(f"/api/patients/{patient['id']}/policy", json={
        "number": "7700123456789012", "valid_until": "2035-12-31", "insurer": "АО «СОГАЗ-Мед»"})
    assert response.status_code == 200
    assert response.json()["status"] == "verified"
    assert client.get(f"/api/patients/{patient['id']}/access").json()["allowed"] is True


def test_unknown_patient_returns_404(client):
    response = client.get("/api/patients/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
