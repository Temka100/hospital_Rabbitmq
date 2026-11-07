"""Компонентные тесты сервиса «Приём пациента».

Визит создаётся так же, как в работе сервиса – вызовом обработчика события
booking.appointment.created, после чего сервис проверяется через HTTP-API.
"""
from datetime import datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app, handle_appointment_created
from app.messaging import get_publisher
from tests.conftest import FakePublisher

PUBLISHER = FakePublisher()
DOCTOR = str(uuid4())


@pytest.fixture(scope="module")
def client():
    app.dependency_overrides[get_publisher] = lambda: PUBLISHER
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def visit(client):
    appointment_id = str(uuid4())
    handle_appointment_created({  # имитация сообщения из RabbitMQ
        "appointment_id": appointment_id, "patient_id": str(uuid4()), "doctor_id": DOCTOR,
        "slot_id": str(uuid4()), "start_time": datetime(2026, 12, 1, 10).isoformat()})
    visits = client.get("/api/visits", params={"doctor_id": DOCTOR}).json()
    return next(v for v in visits if v["appointment_id"] == appointment_id)


def test_visit_in_registrar_list(visit):
    assert visit["status"] == "scheduled"


def test_start_before_arrival_returns_409(client, visit):
    assert client.post(f"/api/visits/{visit['id']}:start").status_code == 409


def test_arrive_and_start(client, visit):
    assert client.post(f"/api/visits/{visit['id']}:arrive").json()["status"] == "arrived"
    assert client.post(f"/api/visits/{visit['id']}:start").json()["status"] == "in_progress"


def test_complete_publishes_event(client, visit):
    response = client.post(f"/api/visits/{visit['id']}:complete", json={
        "is_oms": False,
        "services": [{"code": "B01.047.001", "name": "Приём терапевта", "price": 1500}]})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert PUBLISHER.events[-1][0] == "consultation.visit.completed"


def test_unknown_visit_returns_404(client):
    assert client.get(f"/api/visits/{uuid4()}").status_code == 404
