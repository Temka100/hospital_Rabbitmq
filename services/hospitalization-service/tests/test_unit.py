"""Unit-тесты сервиса «Госпитализация» с моком сервиса «Лечение»."""
from uuid import uuid4

import pytest

from app.errors import BusinessRuleError, ConflictError, NotFoundError
from app.models import AdmitIn, ReferralCreate, ReferralStatus
from app.repository import LocalReferralRepo
from app.service import HospitalizationService


class FakeTreatment:
    """Мок «Лечения»: знает только диагнозы из словаря {(patient, diagnosis): code}."""

    def __init__(self):
        self.diagnoses = {}

    def get_diagnosis(self, patient_id, diagnosis_id):
        key = (patient_id, diagnosis_id)
        if key not in self.diagnoses:
            raise NotFoundError("Диагноз не найден")
        return {"id": str(diagnosis_id), "code": self.diagnoses[key]}


@pytest.fixture()
def service() -> HospitalizationService:
    return HospitalizationService(LocalReferralRepo(), FakeTreatment())


def referral_data(service, code="I21.0") -> ReferralCreate:
    patient, diagnosis = uuid4(), uuid4()
    service.treatment.diagnoses[(patient, diagnosis)] = code
    return ReferralCreate(patient_id=patient, diagnosis_id=diagnosis,
                          department="Кардиологическое отделение", reason="Острый инфаркт")


def test_issue_referral_copies_diagnosis_code(service):
    referral = service.issue_referral(referral_data(service, "I21.0"))
    assert referral.status == ReferralStatus.ISSUED
    assert referral.diagnosis_code == "I21.0"


def test_referral_without_diagnosis_forbidden(service):
    data = ReferralCreate(patient_id=uuid4(), diagnosis_id=uuid4(),
                          department="Терапия", reason="Без диагноза")
    with pytest.raises(BusinessRuleError):
        service.issue_referral(data)


def test_only_one_active_referral(service):
    data = referral_data(service)
    service.issue_referral(data)
    with pytest.raises(ConflictError):
        service.issue_referral(data)


def test_admit(service):
    referral = service.issue_referral(referral_data(service))
    admitted = service.admit(referral.id, AdmitIn(ward="Палата 312"))
    assert admitted.status == ReferralStatus.ADMITTED and admitted.ward == "Палата 312"


def test_admit_twice_forbidden(service):
    referral = service.issue_referral(referral_data(service))
    service.admit(referral.id, AdmitIn(ward="Палата 312"))
    with pytest.raises(ConflictError):
        service.admit(referral.id, AdmitIn(ward="Палата 313"))


def test_new_referral_after_admission_allowed(service):
    data = referral_data(service)
    first = service.issue_referral(data)
    service.admit(first.id, AdmitIn(ward="Палата 312"))
    assert service.issue_referral(data).id != first.id
