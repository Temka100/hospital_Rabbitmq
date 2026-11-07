from sqlalchemy import Column, DateTime, String, Text, Uuid

from app.database import Base


class ReferralDB(Base):
    __tablename__ = "referrals"

    id = Column(Uuid, primary_key=True)
    patient_id = Column(Uuid, nullable=False, index=True)
    diagnosis_id = Column(Uuid, nullable=False)
    diagnosis_code = Column(String(8), nullable=False)
    department = Column(String, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String, nullable=False)
    issued_at = Column(DateTime, nullable=False)
    ward = Column(String, nullable=True)
    admitted_at = Column(DateTime, nullable=True)
