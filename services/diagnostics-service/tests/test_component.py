"""Компонентные тесты сервиса «Диагностика» через HTTP-API (брокер – мок)."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.messaging import get_publisher
from tests.conftest import FakePublisher

PUBLISHER = FakePublisher()
PATIENT = str(uuid4())


@pytest.fixture(scope="module")
def client():
    app.dependency_overrides[get_publisher] = lambda: PUBLISHER
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def exam(client):
    response = client.post("/api/examinations", json={
        "patient_id": PATIENT, "visit_id": str(uuid4()), "doctor_id": str(uuid4()),
        "exam_type": "blood_test"})
    assert response.status_code == 201
    return response.json()


def test_assign(exam):
    assert exam["status"] == "assigned"


def test_invalid_exam_type_returns_422(client):
    response = client.post("/api/examinations", json={
        "patient_id": PATIENT, "visit_id": str(uuid4()), "doctor_id": str(uuid4()),
        "exam_type": "teleportation"})
    assert response.status_code == 422


def test_list_by_patient_and_status(client, exam):
    found = client.get("/api/examinations",
                       params={"patient_id": PATIENT, "status": "assigned"}).json()
    assert [e["id"] for e in found] == [exam["id"]]


def test_add_results(client, exam):
    response = client.post(f"/api/examinations/{exam['id']}/results", json={
        "result": "Гемоглобин 135 г/л – норма", "lab_assistant": "Сидорова А.В."})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert PUBLISHER.events[-1][0] == "diagnostics.results.ready"


def test_add_results_twice_returns_409(client, exam):
    response = client.post(f"/api/examinations/{exam['id']}/results", json={
        "result": "Повтор", "lab_assistant": "Сидорова А.В."})
    assert response.status_code == 409
