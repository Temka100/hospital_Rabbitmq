import enum
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AppointmentStatus(str, enum.Enum):
    BOOKED = "booked"         # запись на приём создана
    CANCELLED = "cancelled"   # запись отменена пациентом


class Appointment(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    doctor_id: UUID
    slot_id: UUID
    start_time: datetime
    status: AppointmentStatus
    created_at: datetime
    cancelled_at: Optional[datetime] = None


class AppointmentCreate(BaseModel):
    patient_id: UUID
    slot_id: UUID
