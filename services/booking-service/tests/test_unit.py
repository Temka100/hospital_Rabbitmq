"""Unit-тесты сервиса «Запись на приём» с моками «Подбора врача» и брокера."""
from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from app.errors import ConflictError, ForbiddenError
from app.models import AppointmentCreate, AppointmentStatus
from app.repository import LocalAppointmentRepo
from app.service import BookingService

FUTURE = datetime.now() + timedelta(days=1)


class FakeDoctorClient:
    """Мок «Подбора врача»: резервирует слот или бросает заданную ошибку."""

    def __init__(self, start_time=FUTURE, error=None):
        self.doctor_id = uuid4()
        self.start_time = start_time
        self.error = error

    def reserve_slot(self, slot_id, patient_id):
        if self.error:
            raise self.error
        return {"id": str(slot_id), "doctor_id": str(self.doctor_id),
                "start_time": self.start_time.isoformat(), "status": "reserved",
                "patient_id": str(patient_id)}


def make_service(publisher, **kwargs) -> BookingService:
    return BookingService(LocalAppointmentRepo(), FakeDoctorClient(**kwargs), publisher)


def test_book_appointment_publishes_event(publisher):
    service = make_service(publisher)
    data = AppointmentCreate(patient_id=uuid4(), slot_id=uuid4())
    appointment = service.book(data)
    assert appointment.status == AppointmentStatus.BOOKED
    assert appointment.doctor_id == service.doctors.doctor_id
    key, payload = publisher.events[0]
    assert key == "booking.appointment.created"
    assert payload["slot_id"] == str(data.slot_id)


def test_booking_fails_if_slot_taken(publisher):
    service = make_service(publisher, error=ConflictError("Слот уже занят"))
    with pytest.raises(ConflictError):
        service.book(AppointmentCreate(patient_id=uuid4(), slot_id=uuid4()))
    assert publisher.events == []          # событие не публикуется
    assert service.list(None, None) == []  # запись не сохраняется


def test_booking_fails_for_unverified_patient(publisher):
    service = make_service(publisher, error=ForbiddenError("Пациент не допущен"))
    with pytest.raises(ForbiddenError):
        service.book(AppointmentCreate(patient_id=uuid4(), slot_id=uuid4()))


def test_cancel_publishes_event(publisher):
    service = make_service(publisher)
    appointment = service.book(AppointmentCreate(patient_id=uuid4(), slot_id=uuid4()))
    cancelled = service.cancel(appointment.id)
    assert cancelled.status == AppointmentStatus.CANCELLED
    assert publisher.events[-1][0] == "booking.appointment.cancelled"


def test_cancel_twice_forbidden(publisher):
    service = make_service(publisher)
    appointment = service.book(AppointmentCreate(patient_id=uuid4(), slot_id=uuid4()))
    service.cancel(appointment.id)
    with pytest.raises(ConflictError):
        service.cancel(appointment.id)


def test_cannot_cancel_started_appointment(publisher):
    service = make_service(publisher, start_time=datetime.now() - timedelta(minutes=5))
    appointment = service.book(AppointmentCreate(patient_id=uuid4(), slot_id=uuid4()))
    with pytest.raises(ConflictError):
        service.cancel(appointment.id)


def test_filter_by_patient(publisher):
    service = make_service(publisher)
    patient = uuid4()
    service.book(AppointmentCreate(patient_id=patient, slot_id=uuid4()))
    service.book(AppointmentCreate(patient_id=uuid4(), slot_id=uuid4()))
    assert len(service.list(patient, None)) == 1
