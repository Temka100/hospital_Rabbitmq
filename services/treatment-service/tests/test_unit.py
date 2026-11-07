"""Unit-тесты сервиса «Лечение» с моком сервиса «Приём пациента»."""
from datetime import datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.errors import BusinessRuleError, ConflictError, NotFoundError
from app.models import DiagnosisCreate, PrescriptionCreate
from app.repository import LocalDiagnosisRepo, LocalExamResultRepo, LocalPrescriptionRepo
from app.service import TreatmentService


class FakeConsultation:
    """Мок «Приёма пациента»: хранит визиты в словаре."""

    def __init__(self):
        self.visits = {}

    def add(self, patient_id, status="in_progress"):
        visit_id = uuid4()
        self.visits[visit_id] = {"id": str(visit_id), "patient_id": str(patient_id),
                                 "doctor_id": str(uuid4()), "status": status}
        return visit_id

    def get_visit(self, visit_id):
        if visit_id not in self.visits:
            raise NotFoundError("Визит не найден")
        return self.visits[visit_id]


@pytest.fixture()
def service() -> TreatmentService:
    return TreatmentService(LocalDiagnosisRepo(), LocalPrescriptionRepo(),
                            LocalExamResultRepo(), FakeConsultation())


@pytest.fixture()
def patient():
    return uuid4()


def diagnose(service, patient, status="in_progress"):
    visit_id = service.consultation.add(patient, status)
    return service.make_diagnosis(patient, DiagnosisCreate(
        visit_id=visit_id, code="J06.9", description="ОРВИ"))


def test_icd10_code_validated():
    with pytest.raises(ValidationError):
        DiagnosisCreate(visit_id=uuid4(), code="ОРВИ", description="Неверный код")


def test_make_diagnosis(service, patient):
    diagnosis = diagnose(service, patient)
    assert diagnosis.code == "J06.9"
    assert service.get_record(patient).diagnoses[0].id == diagnosis.id


def test_diagnosis_only_during_visit(service, patient):
    with pytest.raises(ConflictError):
        diagnose(service, patient, status="completed")


def test_visit_of_other_patient(service, patient):
    visit_id = service.consultation.add(uuid4())
    with pytest.raises(BusinessRuleError):
        service.make_diagnosis(patient, DiagnosisCreate(visit_id=visit_id, code="J06.9",
                                                        description="ОРВИ"))


def test_foreign_diagnosis_hidden(service, patient):
    diagnosis = diagnose(service, patient)
    with pytest.raises(NotFoundError):  # врачебная тайна
        service.get_diagnosis(uuid4(), diagnosis.id)


def test_prescription(service, patient):
    diagnosis = diagnose(service, patient)
    prescription = service.prescribe(patient, PrescriptionCreate(
        diagnosis_id=diagnosis.id, drug="Парацетамол", dosage="3 раза в день",
        duration_days=5))
    assert service.get_record(patient).prescriptions[0].id == prescription.id


def test_results_event_added_once(service, patient):
    event = {"examination_id": str(uuid4()), "patient_id": str(patient),
             "visit_id": str(uuid4()), "exam_type": "blood_test", "result": "Норма",
             "completed_at": datetime.now().isoformat()}
    service.on_results_ready(event)
    service.on_results_ready(event)  # повторная доставка сообщения
    assert len(service.get_record(patient).exam_results) == 1
