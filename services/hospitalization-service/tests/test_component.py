"""Компонентные тесты сервиса «Госпитализация» через HTTP-API («Лечение» – мок)."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.clients import get_treatment_client
from app.errors import NotFoundError
from app.main import app

PATIENT, DIAGNOSIS = str(uuid4()), str(uuid4())


class FakeTreatment:
    def get_diagnosis(self, patient_id, diagnosis_id):
        if (str(patient_id), str(diagnosis_id)) != (PATIENT, DIAGNOSIS):
            raise NotFoundError("Диагноз не найден")
        return {"id": DIAGNOSIS, "code": "I21.0"}


@pytest.fixture(scope="module")
def client():
    app.dependency_overrides[get_treatment_client] = FakeTreatment
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def referral(client):
    response = client.post("/api/referrals", json={
        "patient_id": PATIENT, "diagnosis_id": DIAGNOSIS,
        "department": "Кардиологическое отделение", "reason": "Острый инфаркт"})
    assert response.status_code == 201
    return response.json()


def test_issue_referral(referral):
    assert referral["status"] == "issued" and referral["diagnosis_code"] == "I21.0"


def test_unknown_diagnosis_returns_400(client):
    response = client.post("/api/referrals", json={
        "patient_id": PATIENT, "diagnosis_id": str(uuid4()),
        "department": "Терапия", "reason": "Проверка"})
    assert response.status_code == 400


def test_second_active_referral_returns_409(client, referral):
    response = client.post("/api/referrals", json={
        "patient_id": PATIENT, "diagnosis_id": DIAGNOSIS,
        "department": "Терапия", "reason": "Повтор"})
    assert response.status_code == 409


def test_admit(client, referral):
    response = client.post(f"/api/referrals/{referral['id']}:admit", json={"ward": "Палата 312"})
    assert response.status_code == 200 and response.json()["status"] == "admitted"


def test_list_by_status(client, referral):
    found = client.get("/api/referrals", params={"patient_id": PATIENT,
                                                 "status": "admitted"}).json()
    assert [r["id"] for r in found] == [referral["id"]]
