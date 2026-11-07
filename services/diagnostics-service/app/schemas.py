from sqlalchemy import Column, DateTime, String, Text, Uuid

from app.database import Base


class ExaminationDB(Base):
    __tablename__ = "examinations"

    id = Column(Uuid, primary_key=True)
    patient_id = Column(Uuid, nullable=False, index=True)
    visit_id = Column(Uuid, nullable=False)
    doctor_id = Column(Uuid, nullable=False)
    exam_type = Column(String, nullable=False)
    status = Column(String, nullable=False)
    assigned_at = Column(DateTime, nullable=False)
    result = Column(Text, nullable=True)
    lab_assistant = Column(String, nullable=True)
    completed_at = Column(DateTime, nullable=True)
