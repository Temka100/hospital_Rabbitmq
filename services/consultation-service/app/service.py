from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from app.errors import ConflictError
from app.models import CompleteIn, Visit, VisitStatus


class ConsultationService:
    def __init__(self, repo, publisher=None) -> None:
        self.repo = repo
        self.publisher = publisher

    def _move(self, visit_id: UUID, expected: VisitStatus, new: VisitStatus) -> Visit:
        """Бизнес-правило: визит проходит статусы строго по порядку."""
        visit = self.repo.get(visit_id)
        if visit.status != expected:
            raise ConflictError(
                f"Недопустимый переход: {visit.status.value} -> {new.value}")
        visit.status = new
        return visit

    def list(self, status: Optional[VisitStatus], doctor_id: Optional[UUID]) -> list[Visit]:
        return self.repo.list(status=status, doctor_id=doctor_id)

    def get(self, visit_id: UUID) -> Visit:
        return self.repo.get(visit_id)

    def arrive(self, visit_id: UUID) -> Visit:
        visit = self._move(visit_id, VisitStatus.SCHEDULED, VisitStatus.ARRIVED)
        visit.arrived_at = datetime.now()
        return self.repo.save(visit)

    def start(self, visit_id: UUID) -> Visit:
        visit = self._move(visit_id, VisitStatus.ARRIVED, VisitStatus.IN_PROGRESS)
        visit.started_at = datetime.now()
        return self.repo.save(visit)

    def complete(self, visit_id: UUID, data: CompleteIn) -> Visit:
        visit = self._move(visit_id, VisitStatus.IN_PROGRESS, VisitStatus.COMPLETED)
        visit.completed_at = datetime.now()
        visit.is_oms = data.is_oms
        visit.services = data.services
        self.repo.save(visit)
        self.publisher.publish("consultation.visit.completed", {
            "visit_id": str(visit.id),
            "patient_id": str(visit.patient_id),
            "is_oms": visit.is_oms,
            "services": [s.model_dump() for s in visit.services],
        })
        return visit

    # --- обработчики событий брокера ---------------------------------------
    def on_appointment_created(self, data: dict) -> Visit:
        appointment_id = UUID(data["appointment_id"])
        existing = self.repo.list(appointment_id=appointment_id)
        if existing:  # идемпотентность: повторное сообщение не создаёт дубль
            return existing[0]
        visit = Visit(id=uuid4(), appointment_id=appointment_id,
                      patient_id=UUID(data["patient_id"]),
                      doctor_id=UUID(data["doctor_id"]),
                      scheduled_at=datetime.fromisoformat(data["start_time"]),
                      status=VisitStatus.SCHEDULED)
        return self.repo.add(visit)

    def on_appointment_cancelled(self, data: dict) -> None:
        for visit in self.repo.list(appointment_id=UUID(data["appointment_id"])):
            if visit.status == VisitStatus.SCHEDULED:
                visit.status = VisitStatus.CANCELLED
                self.repo.save(visit)
