from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Uuid

from app.database import Base


class InvoiceDB(Base):
    __tablename__ = "invoices"

    id = Column(Uuid, primary_key=True)
    visit_id = Column(Uuid, nullable=False, unique=True)
    patient_id = Column(Uuid, nullable=False, index=True)
    items = Column(JSON, nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    attempts = Column(Integer, nullable=False, default=0)
    paid_at = Column(DateTime, nullable=True)
    transaction_id = Column(String, nullable=True)
    decline_reason = Column(String, nullable=True)
