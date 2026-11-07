"""Компонентные тесты сервиса «Оплата» через HTTP-API.

Используется эмулятор платёжной системы из самого сервиса (карта *0000 –
отказ), счёт создаётся обработчиком события consultation.visit.completed.
"""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app, handle_visit_completed

PATIENT = str(uuid4())


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def invoice(client):
    handle_visit_completed({"visit_id": str(uuid4()), "patient_id": PATIENT, "is_oms": False,
                            "services": [{"code": "B01.047.001", "name": "Приём терапевта",
                                          "price": 1500}]})
    invoices = client.get("/api/invoices", params={"patient_id": PATIENT}).json()
    assert len(invoices) == 1
    return invoices[0]


def test_invoice_issued_from_event(invoice):
    assert invoice["status"] == "issued" and invoice["amount"] == 1500


def test_manual_invoice_and_duplicate(client):
    body = {"visit_id": str(uuid4()), "patient_id": str(uuid4()),
            "items": [{"code": "A", "name": "УЗИ", "price": 2000}]}
    assert client.post("/api/invoices", json=body).status_code == 201
    assert client.post("/api/invoices", json=body).status_code == 409


def test_declined_payment(client, invoice):
    response = client.post(f"/api/invoices/{invoice['id']}:pay",
                           json={"card_number": "2200123456780000"})
    assert response.status_code == 200 and response.json()["status"] == "declined"


def test_successful_payment(client, invoice):
    response = client.post(f"/api/invoices/{invoice['id']}:pay",
                           json={"card_number": "2200123456781234"})
    body = response.json()
    assert body["status"] == "paid" and body["transaction_id"].startswith("TX-")


def test_second_payment_returns_409(client, invoice):
    response = client.post(f"/api/invoices/{invoice['id']}:pay",
                           json={"card_number": "2200123456781234"})
    assert response.status_code == 409
