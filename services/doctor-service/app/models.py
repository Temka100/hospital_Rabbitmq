import enum
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Doctor(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    specialty: str
    cabinet: str
    created_at: datetime


class DoctorCreate(BaseModel):
    full_name: str = Field(min_length=3, examples=["Петров Пётр Петрович"])
    specialty: str = Field(min_length=3, examples=["терапевт"])
    cabinet: str = Field(examples=["204"])


class SlotStatus(str, enum.Enum):
    FREE = "free"
    RESERVED = "reserved"


class Slot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    doctor_id: UUID
    start_time: datetime
    end_time: datetime
    status: SlotStatus
    patient_id: Optional[UUID] = None


class SlotCreate(BaseModel):
    start_time: datetime = Field(examples=["2026-11-20T10:00:00"])
    end_time: datetime = Field(examples=["2026-11-20T10:30:00"])


class ReserveIn(BaseModel):
    patient_id: UUID
