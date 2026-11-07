"""Unit-тесты сервиса «Верификация»: бизнес-объекты и бизнес-логика без БД."""
from datetime import date, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.errors import ConflictError, NotFoundError
from app.models import PatientCreate, PatientStatus, PolicyIn
from app.repository import LocalPatientRepo
from app.service import OmsRegistryClient, VerificationService


@pytest.fixture()
def service() -> VerificationService:
    return VerificationService(LocalPatientRepo())  # in-memory репозиторий вместо БД


@pytest.fixture()
def patient_data() -> PatientCreate:
    return PatientCreate(full_name="Иванов Иван Иванович", birth_date=date(1990, 5, 17),
                         passport="4510 123456", phone="+79161234567")


def valid_policy() -> PolicyIn:
    return PolicyIn(number="7700123456789012", valid_until=date.today() + timedelta(days=365),
                    insurer="АО «СОГАЗ-Мед»")


def test_passport_format_validated():
    with pytest.raises(ValidationError):
        PatientCreate(full_name="Иванов И.И.", birth_date=date(1990, 1, 1),
                      passport="451012345", phone="+79161234567")


def test_policy_number_must_have_16_digits():
    with pytest.raises(ValidationError):
        PolicyIn(number="12345", valid_until=date(2030, 1, 1), insurer="СОГАЗ")


def test_register_patient(service, patient_data):
    patient = service.register_patient(patient_data)
    assert patient.status == PatientStatus.REGISTERED
    assert service.get_patient(patient.id).passport == "4510 123456"


def test_register_duplicate_passport(service, patient_data):
    service.register_patient(patient_data)
    with pytest.raises(ConflictError):
        service.register_patient(patient_data)


def test_valid_policy_verifies_patient(service, patient_data):
    patient = service.register_patient(patient_data)
    patient = service.attach_policy(patient.id, valid_policy())
    assert patient.status == PatientStatus.VERIFIED
    assert service.check_access(patient.id).allowed is True


def test_expired_policy_rejected(service, patient_data):
    patient = service.register_patient(patient_data)
    policy = valid_policy()
    policy.valid_until = date.today() - timedelta(days=1)
    patient = service.attach_policy(patient.id, policy)
    assert patient.status == PatientStatus.REJECTED
    access = service.check_access(patient.id)
    assert access.allowed is False and "истёк" in access.reason


def test_unverified_patient_has_no_access(service, patient_data):
    patient = service.register_patient(patient_data)
    assert service.check_access(patient.id).allowed is False


def test_unknown_patient(service):
    with pytest.raises(NotFoundError):
        service.check_access(uuid4())


def test_registry_rejects_unknown_policy():
    ok, reason = OmsRegistryClient().check_policy("0000123456789012", date(2030, 1, 1))
    assert ok is False and "не найден" in reason
