from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, Uuid

from app.database import Base


class DiagnosisDB(Base):
    __tablename__ = "diagnoses"

    id = Column(Uuid, primary_key=True)
    patient_id = Column(Uuid, nullable=False, index=True)
    visit_id = Column(Uuid, nullable=False)
    doctor_id = Column(Uuid, nullable=False)
    code = Column(String(8), nullable=False)
    description = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False)


class PrescriptionDB(Base):
    __tablename__ = "prescriptions"

    id = Column(Uuid, primary_key=True)
    patient_id = Column(Uuid, nullable=False, index=True)
    diagnosis_id = Column(Uuid, ForeignKey("diagnoses.id"), nullable=False)
    drug = Column(String, nullable=False)
    dosage = Column(String, nullable=False)
    duration_days = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False)


class ExamResultDB(Base):
    __tablename__ = "exam_results"

    id = Column(Uuid, primary_key=True)
    patient_id = Column(Uuid, nullable=False, index=True)
    visit_id = Column(Uuid, nullable=False)
    exam_type = Column(String, nullable=False)
    result = Column(Text, nullable=False)
    completed_at = Column(DateTime, nullable=False)
