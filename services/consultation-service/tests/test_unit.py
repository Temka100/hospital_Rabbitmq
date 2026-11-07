"""Unit-тесты сервиса «Приём пациента»: статусы визита и обработка событий."""
from datetime import datetime
from uuid import uuid4

import pytest

from app.errors import ConflictError
from app.models import CompleteIn, ServiceItem, VisitStatus
from app.repository import LocalVisitRepo
from app.service import ConsultationService


def appointment_event(**override) -> dict:
    event = {"appointment_id": str(uuid4()), "patient_id": str(uuid4()),
             "doctor_id": str(uuid4()), "slot_id": str(uuid4()),
             "start_time": datetime(2026, 12, 1, 10, 0).isoformat()}
    event.update(override)
    return event


@pytest.fixture()
def service(publisher) -> ConsultationService:
    return ConsultationService(LocalVisitRepo(), publisher)


def test_visit_created_from_event(service):
    visit = service.on_appointment_created(appointment_event())
    assert visit.status == VisitStatus.SCHEDULED
    assert service.list(VisitStatus.SCHEDULED, None)[0].id == visit.id


def test_duplicate_event_is_idempotent(service):
    event = appointment_event()
    first = service.on_appointment_created(event)
    second = service.on_appointment_created(event)
    assert first.id == second.id
    assert len(service.list(None, None)) == 1


def test_full_visit_lifecycle(service, publisher):
    visit = service.on_appointment_created(appointment_event())
    service.arrive(visit.id)
    service.start(visit.id)
    data = CompleteIn(is_oms=False, services=[
        ServiceItem(code="B01.047.001", name="Приём терапевта", price=1500)])
    done = service.complete(visit.id, data)
    assert done.status == VisitStatus.COMPLETED
    key, payload = publisher.events[0]
    assert key == "consultation.visit.completed"
    assert payload["services"][0]["price"] == 1500 and payload["is_oms"] is False


def test_cannot_start_without_arrival(service):
    visit = service.on_appointment_created(appointment_event())
    with pytest.raises(ConflictError):
        service.start(visit.id)


def test_cannot_complete_twice(service):
    visit = service.on_appointment_created(appointment_event())
    service.arrive(visit.id)
    service.start(visit.id)
    service.complete(visit.id, CompleteIn(is_oms=True))
    with pytest.raises(ConflictError):
        service.complete(visit.id, CompleteIn(is_oms=True))


def test_cancel_event_cancels_scheduled_visit(service):
    event = appointment_event()
    visit = service.on_appointment_created(event)
    service.on_appointment_cancelled({"appointment_id": event["appointment_id"]})
    assert service.get(visit.id).status == VisitStatus.CANCELLED
