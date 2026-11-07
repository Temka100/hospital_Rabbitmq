from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.messaging import EventPublisher, get_publisher
from app.models import CompleteIn, Visit, VisitStatus
from app.repository import DbVisitRepo
from app.service import ConsultationService

router = APIRouter(prefix="/visits", tags=["Visits"])


def get_service(db: Session = Depends(get_db),
                publisher: EventPublisher = Depends(get_publisher)) -> ConsultationService:
    return ConsultationService(DbVisitRepo(db), publisher)


@router.get("")
def list_visits(status: Optional[VisitStatus] = None, doctor_id: Optional[UUID] = None,
                service: ConsultationService = Depends(get_service)) -> list[Visit]:
    return service.list(status, doctor_id)


@router.get("/{visit_id}")
def get_visit(visit_id: UUID, service: ConsultationService = Depends(get_service)) -> Visit:
    return service.get(visit_id)


@router.post("/{visit_id}:arrive")
def arrive(visit_id: UUID, service: ConsultationService = Depends(get_service)) -> Visit:
    return service.arrive(visit_id)


@router.post("/{visit_id}:start")
def start(visit_id: UUID, service: ConsultationService = Depends(get_service)) -> Visit:
    return service.start(visit_id)


@router.post("/{visit_id}:complete")
def complete(visit_id: UUID, data: CompleteIn,
             service: ConsultationService = Depends(get_service)) -> Visit:
    return service.complete(visit_id, data)
