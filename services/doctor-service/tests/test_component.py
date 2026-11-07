"""Компонентные тесты сервиса «Подбор врача».

Сервис тестируется снаружи – через HTTP-API. Внешний сервис «Верификация»
подменён моком через dependency_overrides, чтобы тест не зависел от него.
"""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.clients import get_verification_client
from app.main import app

VERIFIED = uuid4()


class FakeVerification:
    def check_access(self, patient_id):
        ok = str(patient_id) == str(VERIFIED)
        return {"patient_id": str(patient_id), "allowed": ok, "reason": "Полис не подтверждён"}


@pytest.fixture(scope="module")
def client():
    app.dependency_overrides[get_verification_client] = FakeVerification
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def doctor(client):
    response = client.post("/api/doctors", json={"full_name": "Петров Пётр Петрович",
                                                 "specialty": "терапевт", "cabinet": "204"})
    assert response.status_code == 201
    return response.json()


@pytest.fixture(scope="module")
def slot(client, doctor):
    response = client.post(f"/api/doctors/{doctor['id']}/slots", json={
        "start_time": "2026-12-01T10:00:00", "end_time": "2026-12-01T10:30:00"})
    assert response.status_code == 201
    return response.json()


def test_list_doctors_with_pagination(client, doctor):
    body = client.get("/api/doctors", params={"specialty": "терапевт",
                                              "offset": 0, "count": 1}).json()
    assert len(body) == 1 and body[0]["specialty"] == "терапевт"


def test_overlapping_slot_returns_409(client, doctor, slot):
    response = client.post(f"/api/doctors/{doctor['id']}/slots", json={
        "start_time": "2026-12-01T10:15:00", "end_time": "2026-12-01T10:45:00"})
    assert response.status_code == 409


def test_unverified_patient_gets_403(client, slot):
    response = client.post(f"/api/slots/{slot['id']}:reserve", json={"patient_id": str(uuid4())})
    assert response.status_code == 403


def test_reserve_slot(client, doctor, slot):
    response = client.post(f"/api/slots/{slot['id']}:reserve",
                           json={"patient_id": str(VERIFIED)})
    assert response.status_code == 200
    assert response.json()["status"] == "reserved"
    free = client.get(f"/api/doctors/{doctor['id']}/slots", params={"free_only": True}).json()
    assert slot["id"] not in [s["id"] for s in free]


def test_double_reserve_returns_409(client, slot):
    response = client.post(f"/api/slots/{slot['id']}:reserve",
                           json={"patient_id": str(VERIFIED)})
    assert response.status_code == 409
