from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.messaging import EventPublisher, get_publisher
from app.models import Examination, ExaminationCreate, ExamStatus, ExamType, ResultIn
from app.repository import DbExaminationRepo
from app.service import DiagnosticsService

router = APIRouter(prefix="/examinations", tags=["Examinations"])


def get_service(db: Session = Depends(get_db),
                publisher: EventPublisher = Depends(get_publisher)) -> DiagnosticsService:
    return DiagnosticsService(DbExaminationRepo(db), publisher)


@router.post("", status_code=201)
def assign(data: ExaminationCreate,
           service: DiagnosticsService = Depends(get_service)) -> Examination:
    return service.assign(data)


@router.get("")
def list_examinations(patient_id: Optional[UUID] = None,
                      status: Optional[ExamStatus] = None,
                      exam_type: Optional[ExamType] = None,
                      service: DiagnosticsService = Depends(get_service)) -> list[Examination]:
    return service.list(patient_id, status, exam_type)


@router.get("/{exam_id}")
def get_examination(exam_id: UUID,
                    service: DiagnosticsService = Depends(get_service)) -> Examination:
    return service.get(exam_id)


@router.post("/{exam_id}/results")
def add_result(exam_id: UUID, data: ResultIn,
               service: DiagnosticsService = Depends(get_service)) -> Examination:
    return service.add_result(exam_id, data)
