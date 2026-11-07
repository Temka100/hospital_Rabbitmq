from sqlalchemy import JSON, Boolean, Column, DateTime, String, Uuid

from app.database import Base


class VisitDB(Base):
    __tablename__ = "visits"

    id = Column(Uuid, primary_key=True)
    appointment_id = Column(Uuid, nullable=False, unique=True)
    patient_id = Column(Uuid, nullable=False, index=True)
    doctor_id = Column(Uuid, nullable=False, index=True)
    scheduled_at = Column(DateTime, nullable=False)
    status = Column(String, nullable=False)
    arrived_at = Column(DateTime, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    is_oms = Column(Boolean, nullable=True)
    services = Column(JSON, nullable=False, default=list)
