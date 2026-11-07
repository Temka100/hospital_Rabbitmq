import enum
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VisitStatus(str, enum.Enum):
    SCHEDULED = "scheduled"      # визит создан по записи на приём
    ARRIVED = "arrived"          # регистратор отметил прибытие
    IN_PROGRESS = "in_progress"  # врач начал приём
    COMPLETED = "completed"      # приём завершён
    CANCELLED = "cancelled"      # запись отменена


class ServiceItem(BaseModel):
    """Оказанная на приёме услуга (позиция прейскуранта)."""
    code: str = Field(examples=["B01.047.001"])
    name: str = Field(examples=["Приём врача-терапевта"])
    price: float = Field(ge=0, examples=[1500.0])


class Visit(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    appointment_id: UUID
    patient_id: UUID
    doctor_id: UUID
    scheduled_at: datetime
    status: VisitStatus
    arrived_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    is_oms: Optional[bool] = None
    services: list[ServiceItem] = []


class CompleteIn(BaseModel):
    is_oms: bool = Field(description="true – приём по полису ОМС, счёт не выставляется")
    services: list[ServiceItem] = []
