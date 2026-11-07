"""Компонентные тесты сервиса «Лечение» через HTTP-API.

Сервис «Приём пациента» подменён моком; событие из «Диагностики»
подаётся напрямую в обработчик, как это делает consumer RabbitMQ.
"""
from datetime import datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.clients import get_consultation_client
from app.errors import NotFoundError
from app.main import app, handle_results_ready

PATIENT = str(uuid4())
VISIT = str(uuid4())


class FakeConsultation:
    def get_visit(self, visit_id):
        if str(visit_id) != VISIT:
            raise NotFoundError("Визит не найден")
        return {"id": VISIT, "patient_id": PATIENT, "doctor_id": str(uuid4()),
                "status": "in_progress"}


@pytest.fixture(scope="module")
def client():
    app.dependency_overrides[get_consultation_client] = FakeConsultation
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def diagnosis(client):
    response = client.post(f"/api/records/{PATIENT}/diagnoses", json={
        "visit_id": VISIT, "code": "J06.9", "description": "ОРВИ"})
    assert response.status_code == 201
    return response.json()


def test_diagnosis_created(diagnosis):
    assert diagnosis["code"] == "J06.9"


def test_unknown_visit_returns_404(client):
    response = client.post(f"/api/records/{PATIENT}/diagnoses", json={
        "visit_id": str(uuid4()), "code": "J06.9", "description": "ОРВИ"})
    assert response.status_code == 404


def test_get_diagnosis(client, diagnosis):
    response = client.get(f"/api/records/{PATIENT}/diagnoses/{diagnosis['id']}")
    assert response.status_code == 200
    assert client.get(f"/api/records/{uuid4()}/diagnoses/{diagnosis['id']}").status_code == 404


def test_prescription(client, diagnosis):
    response = client.post(f"/api/records/{PATIENT}/prescriptions", json={
        "diagnosis_id": diagnosis["id"], "drug": "Парацетамол 500 мг",
        "dosage": "по 1 таблетке 3 раза в день", "duration_days": 5})
    assert response.status_code == 201


def test_medical_record_with_exam_results(client):
    handle_results_ready({"examination_id": str(uuid4()), "patient_id": PATIENT,
                          "visit_id": VISIT, "exam_type": "blood_test", "result": "Норма",
                          "completed_at": datetime.now().isoformat()})
    record = client.get(f"/api/records/{PATIENT}").json()
    assert len(record["diagnoses"]) == 1
    assert len(record["prescriptions"]) == 1
    assert record["exam_results"][0]["result"] == "Норма"
