import enum
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReferralStatus(str, enum.Enum):
    ISSUED = "issued"        # направление в стационар выдано
    ADMITTED = "admitted"    # пациент госпитализирован


class Referral(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    diagnosis_id: UUID
    diagnosis_code: str      # копия кода МКБ-10 из «Лечения» на момент выдачи
    department: str
    reason: str
    status: ReferralStatus
    issued_at: datetime
    ward: Optional[str] = None
    admitted_at: Optional[datetime] = None


class ReferralCreate(BaseModel):
    patient_id: UUID
    diagnosis_id: UUID
    department: str = Field(min_length=3, examples=["Терапевтическое отделение"])
    reason: str = Field(min_length=3, examples=["Необходимо круглосуточное наблюдение"])


class AdmitIn(BaseModel):
    ward: str = Field(min_length=1, examples=["Палата 312"])
