from sqlalchemy import Column, DateTime, String, Uuid

from app.database import Base


class AppointmentDB(Base):
    __tablename__ = "appointments"

    id = Column(Uuid, primary_key=True)
    patient_id = Column(Uuid, nullable=False, index=True)
    doctor_id = Column(Uuid, nullable=False)
    slot_id = Column(Uuid, nullable=False)
    start_time = Column(DateTime, nullable=False)
    status = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    cancelled_at = Column(DateTime, nullable=True)
