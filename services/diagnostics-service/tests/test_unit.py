"""Unit-тесты сервиса «Диагностика»."""
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.errors import ConflictError, NotFoundError
from app.models import ExaminationCreate, ExamStatus, ExamType, ResultIn
from app.repository import LocalExaminationRepo
from app.service import DiagnosticsService


@pytest.fixture()
def service(publisher) -> DiagnosticsService:
    return DiagnosticsService(LocalExaminationRepo(), publisher)


def new_exam(patient_id=None, exam_type=ExamType.BLOOD_TEST) -> ExaminationCreate:
    return ExaminationCreate(patient_id=patient_id or uuid4(), visit_id=uuid4(),
                             doctor_id=uuid4(), exam_type=exam_type)


def test_unknown_exam_type_rejected():
    with pytest.raises(ValidationError):
        ExaminationCreate(patient_id=uuid4(), visit_id=uuid4(), doctor_id=uuid4(),
                          exam_type="mri_unknown")


def test_assign_examination(service):
    exam = service.assign(new_exam())
    assert exam.status == ExamStatus.ASSIGNED and exam.result is None


def test_add_result_publishes_event(service, publisher):
    exam = service.assign(new_exam())
    done = service.add_result(exam.id, ResultIn(result="Норма", lab_assistant="Сидорова А.В."))
    assert done.status == ExamStatus.COMPLETED
    key, payload = publisher.events[0]
    assert key == "diagnostics.results.ready"
    assert payload["examination_id"] == str(exam.id) and payload["result"] == "Норма"


def test_result_cannot_be_added_twice(service):
    exam = service.assign(new_exam())
    service.add_result(exam.id, ResultIn(result="Норма", lab_assistant="Сидорова А.В."))
    with pytest.raises(ConflictError):
        service.add_result(exam.id, ResultIn(result="Иное", lab_assistant="Сидорова А.В."))


def test_filters(service):
    patient = uuid4()
    service.assign(new_exam(patient, ExamType.ECG))
    service.assign(new_exam(patient, ExamType.XRAY))
    service.assign(new_exam())
    assert len(service.list(patient, None, None)) == 2
    assert len(service.list(patient, None, ExamType.ECG)) == 1


def test_unknown_examination(service):
    with pytest.raises(NotFoundError):
        service.get(uuid4())
