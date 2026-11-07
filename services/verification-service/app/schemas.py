from sqlalchemy import Column, Date, DateTime, String, Uuid

from app.database import Base


class PatientDB(Base):
    __tablename__ = "patients"

    id = Column(Uuid, primary_key=True)
    full_name = Column(String, nullable=False)
    birth_date = Column(Date, nullable=False)
    passport = Column(String, nullable=False, unique=True)
    phone = Column(String, nullable=False)
    status = Column(String, nullable=False)
    policy_number = Column(String, nullable=True)
    policy_valid_until = Column(Date, nullable=True)
    insurer = Column(String, nullable=True)
    reject_reason = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False)
