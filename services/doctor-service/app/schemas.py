from sqlalchemy import Column, DateTime, ForeignKey, String, Uuid

from app.database import Base


class DoctorDB(Base):
    __tablename__ = "doctors"

    id = Column(Uuid, primary_key=True)
    full_name = Column(String, nullable=False)
    specialty = Column(String, nullable=False, index=True)
    cabinet = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)


class SlotDB(Base):
    __tablename__ = "slots"

    id = Column(Uuid, primary_key=True)
    doctor_id = Column(Uuid, ForeignKey("doctors.id"), nullable=False, index=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(String, nullable=False)
    patient_id = Column(Uuid, nullable=True)
