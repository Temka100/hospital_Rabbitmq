"""Unit-тесты сервиса «Оплата» с моком внешней платёжной системы."""
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.errors import ConflictError
from app.models import InvoiceCreate, InvoiceItem, InvoiceStatus, PayIn
from app.repository import LocalInvoiceRepo
from app.service import PaymentService


class FakeGateway:
    """Мок платёжной системы: успешность платежа задаётся в тесте."""

    def __init__(self, success=True):
        self.success = success
        self.charged = []

    def charge(self, card_number, amount):
        self.charged.append(amount)
        if self.success:
            return {"success": True, "transaction_id": "TX-TEST"}
        return {"success": False, "reason": "Недостаточно средств на карте"}


@pytest.fixture()
def service() -> PaymentService:
    return PaymentService(LocalInvoiceRepo(), FakeGateway())


def visit_event(is_oms=False, services=None) -> dict:
    return {"visit_id": str(uuid4()), "patient_id": str(uuid4()), "is_oms": is_oms,
            "services": services if services is not None else [
                {"code": "B01.047.001", "name": "Приём терапевта", "price": 1500},
                {"code": "B03.016.002", "name": "Общий анализ крови", "price": 650.5}]}


def test_card_number_validated():
    with pytest.raises(ValidationError):
        PayIn(card_number="1234")


def test_invoice_amount_is_sum_of_items(service):
    invoice = service.create_invoice(InvoiceCreate(visit_id=uuid4(), patient_id=uuid4(), items=[
        InvoiceItem(code="A", name="Услуга 1", price=100.1),
        InvoiceItem(code="B", name="Услуга 2", price=200.2)]))
    assert invoice.amount == 300.3 and invoice.status == InvoiceStatus.ISSUED


def test_paid_visit_creates_invoice(service):
    invoice = service.on_visit_completed(visit_event())
    assert invoice.amount == 2150.5


def test_oms_visit_creates_no_invoice(service):
    assert service.on_visit_completed(visit_event(is_oms=True)) is None
    assert service.list(None, None) == []


def test_duplicate_event_creates_one_invoice(service):
    event = visit_event()
    service.on_visit_completed(event)
    service.on_visit_completed(event)
    assert len(service.list(None, None)) == 1


def test_successful_payment(service):
    invoice = service.on_visit_completed(visit_event())
    paid = service.pay(invoice.id, "2200123456781234")
    assert paid.status == InvoiceStatus.PAID and paid.transaction_id == "TX-TEST"


def test_declined_payment_can_be_retried(service):
    invoice = service.on_visit_completed(visit_event())
    service.gateway.success = False
    declined = service.pay(invoice.id, "2200123456780000")
    assert declined.status == InvoiceStatus.DECLINED and declined.decline_reason
    service.gateway.success = True
    paid = service.pay(invoice.id, "2200123456781234")
    assert paid.status == InvoiceStatus.PAID and paid.attempts == 2


def test_cannot_pay_twice(service):
    invoice = service.on_visit_completed(visit_event())
    service.pay(invoice.id, "2200123456781234")
    with pytest.raises(ConflictError):
        service.pay(invoice.id, "2200123456781234")
