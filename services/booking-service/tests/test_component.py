"""Компонентные тесты сервиса «Запись на приём» через HTTP-API.

«Подбор врача» и RabbitMQ подменены моками через dependency_overrides.
"""
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.clients import get_doctor_client
from app.errors import ConflictError
from app.main import app
from app.messaging import get_publisher
from tests.conftest import FakePublisher

PUBLISHER = FakePublisher()
RESERVED: set[str] = set()


class FakeDoctorClient:
    def reserve_slot(self, slot_id, patient_id):
        if str(slot_id) in RESERVED:
            raise ConflictError("Слот уже занят")
        RESERVED.add(str(slot_id))
        return {"doctor_id": str(uuid4()),
                "start_time": (datetime.now() + timedelta(days=2)).isoformat()}


@pytest.fixture(scope="module")
def client():
    app.dependency_overrides[get_doctor_client] = FakeDoctorClient
    app.dependency_overrides[get_publisher] = lambda: PUBLISHER
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def booking(client):
    response = client.post("/api/appointments",
                           json={"patient_id": str(uuid4()), "slot_id": str(uuid4())})
    assert response.status_code == 201
    return response.json()


def test_book(booking):
    assert booking["status"] == "booked"
    assert PUBLISHER.events[0][0] == "booking.appointment.created"


def test_same_slot_returns_409(client, booking):
    response = client.post("/api/appointments",
                           json={"patient_id": str(uuid4()), "slot_id": booking["slot_id"]})
    assert response.status_code == 409


def test_get_and_filter(client, booking):
    assert client.get(f"/api/appointments/{booking['id']}").json()["id"] == booking["id"]
    found = client.get("/api/appointments", params={"patient_id": booking["patient_id"]}).json()
    assert [a["id"] for a in found] == [booking["id"]]


def test_cancel(client, booking):
    response = client.post(f"/api/appointments/{booking['id']}:cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert PUBLISHER.events[-1][0] == "booking.appointment.cancelled"


def test_cancel_again_returns_409(client, booking):
    assert client.post(f"/api/appointments/{booking['id']}:cancel").status_code == 409
