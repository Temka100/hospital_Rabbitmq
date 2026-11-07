from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from app.errors import ConflictError
from app.models import (Examination, ExaminationCreate, ExamStatus, ExamType,
                        ResultIn)


class DiagnosticsService:
    def __init__(self, repo, publisher=None) -> None:
        self.repo = repo
        self.publisher = publisher

    def assign(self, data: ExaminationCreate) -> Examination:
        exam = Examination(id=uuid4(), status=ExamStatus.ASSIGNED,
                           assigned_at=datetime.now(), **data.model_dump())
        return self.repo.add(exam)

    def get(self, exam_id: UUID) -> Examination:
        return self.repo.get(exam_id)

    def list(self, patient_id: Optional[UUID], status: Optional[ExamStatus],
             exam_type: Optional[ExamType]) -> list[Examination]:
        return self.repo.list(patient_id=patient_id, status=status, exam_type=exam_type)

    def add_result(self, exam_id: UUID, data: ResultIn) -> Examination:
        exam = self.repo.get(exam_id)
        if exam.status == ExamStatus.COMPLETED:
            raise ConflictError("Результаты обследования уже внесены")
        exam.status = ExamStatus.COMPLETED
        exam.result = data.result
        exam.lab_assistant = data.lab_assistant
        exam.completed_at = datetime.now()
        self.repo.save(exam)
        # результаты асинхронно попадают в медицинскую карту («Лечение»)
        self.publisher.publish("diagnostics.results.ready", {
            "examination_id": str(exam.id),
            "patient_id": str(exam.patient_id),
            "visit_id": str(exam.visit_id),
            "exam_type": exam.exam_type.value,
            "result": exam.result,
            "completed_at": exam.completed_at.isoformat(),
        })
        return exam
