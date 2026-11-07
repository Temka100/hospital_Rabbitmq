"""Unit-тесты сервиса «Подбор врача» с моком сервиса «Верификация»."""
from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from app.errors import BusinessRuleError, ConflictError, ForbiddenError, NotFoundError
from app.models import DoctorCreate, SlotCreate, SlotStatus
from app.repository import LocalDoctorRepo, LocalSlotRepo
from app.service import DoctorService

T0 = datetime(2026, 12, 1, 10, 0)


class FakeVerification:
    """Мок «Верификации»: допускает только пациентов из списка allowed."""

    def __init__(self, allowed=()):
        self.allowed = set(allowed)
        self.calls = []

    def check_access(self, patient_id):
        self.calls.append(patient_id)
        ok = patient_id in self.allowed
        return {"patient_id": str(patient_id), "allowed": ok,
                "reason": None if ok else "Полис ОМС не подтверждён"}


@pytest.fixture()
def patient_id():
    return uuid4()


@pytest.fixture()
def service(patient_id) -> DoctorService:
    return DoctorService(LocalDoctorRepo(), LocalSlotRepo(), FakeVerification([patient_id]))


@pytest.fixture()
def doctor(service):
    return service.create_doctor(DoctorCreate(full_name="Петров П.П.", specialty="терапевт",
                                              cabinet="204"))


def slot_at(minutes: int, length: int = 30) -> SlotCreate:
    start = T0 + timedelta(minutes=minutes)
    return SlotCreate(start_time=start, end_time=start + timedelta(minutes=length))


def test_filter_doctors_by_specialty(service, doctor):
    service.create_doctor(DoctorCreate(full_name="Смирнова А.А.", specialty="невролог",
                                       cabinet="301"))
    found = service.list_doctors("терапевт", 0, 20)
    assert [d.id for d in found] == [doctor.id]


def test_add_slot(service, doctor):
    slot = service.add_slot(doctor.id, slot_at(0))
    assert slot.status == SlotStatus.FREE


def test_slot_end_before_start(service, doctor):
    with pytest.raises(BusinessRuleError):
        service.add_slot(doctor.id, SlotCreate(start_time=T0, end_time=T0))


def test_overlapping_slots_forbidden(service, doctor):
    service.add_slot(doctor.id, slot_at(0))
    with pytest.raises(ConflictError):
        service.add_slot(doctor.id, slot_at(15))


def test_slot_for_unknown_doctor(service):
    with pytest.raises(NotFoundError):
        service.add_slot(uuid4(), slot_at(0))


def test_reserve_slot_calls_verification(service, doctor, patient_id):
    slot = service.add_slot(doctor.id, slot_at(0))
    reserved = service.reserve_slot(slot.id, patient_id)
    assert reserved.status == SlotStatus.RESERVED
    assert reserved.patient_id == patient_id
    assert service.verification.calls == [patient_id]


def test_double_booking_prevented(service, doctor, patient_id):
    slot = service.add_slot(doctor.id, slot_at(0))
    service.reserve_slot(slot.id, patient_id)
    with pytest.raises(ConflictError):
        service.reserve_slot(slot.id, patient_id)


def test_unverified_patient_cannot_reserve(service, doctor):
    slot = service.add_slot(doctor.id, slot_at(0))
    with pytest.raises(ForbiddenError):
        service.reserve_slot(slot.id, uuid4())


def test_appointment_cancelled_event_releases_slot(service, doctor, patient_id):
    slot = service.add_slot(doctor.id, slot_at(0))
    service.reserve_slot(slot.id, patient_id)
    service.on_appointment_cancelled({"slot_id": str(slot.id)})
    assert service.list_slots(doctor.id, free_only=True)[0].id == slot.id
