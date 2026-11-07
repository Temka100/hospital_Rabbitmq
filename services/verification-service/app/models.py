import enum
from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PatientStatus(str, enum.Enum):
    REGISTERED = "registered"   # учётная запись создана, полис не подтверждён
    VERIFIED = "verified"       # полис ОМС подтверждён – доступ разрешён
    REJECTED = "rejected"       # полис не прошёл проверку


class Patient(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    birth_date: date
    passport: str
    phone: str
    status: PatientStatus
    policy_number: Optional[str] = None
    policy_valid_until: Optional[date] = None
    insurer: Optional[str] = None
    reject_reason: Optional[str] = None
    created_at: datetime


class PatientCreate(BaseModel):
    full_name: str = Field(min_length=3, examples=["Иванов Иван Иванович"])
    birth_date: date = Field(examples=["1990-05-17"])
    passport: str = Field(pattern=r"^\d{4} \d{6}$", examples=["4510 123456"])
    phone: str = Field(pattern=r"^\+7\d{10}$", examples=["+79161234567"])


class PolicyIn(BaseModel):
    number: str = Field(pattern=r"^\d{16}$", examples=["7700123456789012"])
    valid_until: date = Field(examples=["2030-12-31"])
    insurer: str = Field(min_length=2, examples=["АО «СОГАЗ-Мед»"])


class AccessOut(BaseModel):
    patient_id: UUID
    allowed: bool
    reason: Optional[str] = None
