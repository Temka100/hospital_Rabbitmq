from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Diagnosis(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    visit_id: UUID
    doctor_id: UUID
    code: str              # код по МКБ-10
    description: str
    created_at: datetime


class DiagnosisCreate(BaseModel):
    visit_id: UUID
    code: str = Field(pattern=r"^[A-Z]\d{2}(\.\d{1,2})?$", examples=["J06.9"])
    description: str = Field(min_length=3, examples=["Острая инфекция верхних дыхательных путей"])


class Prescription(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    diagnosis_id: UUID
    drug: str
    dosage: str
    duration_days: int
    created_at: datetime


class PrescriptionCreate(BaseModel):
    diagnosis_id: UUID
    drug: str = Field(min_length=2, examples=["Парацетамол 500 мг"])
    dosage: str = Field(min_length=2, examples=["по 1 таблетке 3 раза в день"])
    duration_days: int = Field(ge=1, le=365, examples=[5])


class ExamResult(BaseModel):
    """Результат обследования, полученный из сервиса «Диагностика»."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID               # = examination_id из «Диагностики»
    patient_id: UUID
    visit_id: UUID
    exam_type: str
    result: str
    completed_at: datetime


class MedicalRecord(BaseModel):
    """Медицинская карта пациента – агрегат, собранный из записей."""
    patient_id: UUID
    diagnoses: list[Diagnosis]
    prescriptions: list[Prescription]
    exam_results: list[ExamResult]
