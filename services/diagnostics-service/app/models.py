import enum
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ExamType(str, enum.Enum):
    BLOOD_TEST = "blood_test"      # общий анализ крови
    URINE_TEST = "urine_test"      # общий анализ мочи
    ULTRASOUND = "ultrasound"      # УЗИ
    XRAY = "xray"                  # рентген
    ECG = "ecg"                    # ЭКГ


class ExamStatus(str, enum.Enum):
    ASSIGNED = "assigned"    # обследование назначено врачом
    COMPLETED = "completed"  # лаборант внёс результаты


class Examination(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    visit_id: UUID
    doctor_id: UUID
    exam_type: ExamType
    status: ExamStatus
    assigned_at: datetime
    result: Optional[str] = None
    lab_assistant: Optional[str] = None
    completed_at: Optional[datetime] = None


class ExaminationCreate(BaseModel):
    patient_id: UUID
    visit_id: UUID
    doctor_id: UUID
    exam_type: ExamType


class ResultIn(BaseModel):
    result: str = Field(min_length=3, examples=["Гемоглобин 135 г/л, лейкоциты 6,1×10⁹/л – норма"])
    lab_assistant: str = Field(min_length=3, examples=["Сидорова А.В."])
