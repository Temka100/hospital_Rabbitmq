import enum
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InvoiceStatus(str, enum.Enum):
    ISSUED = "issued"      # счёт выставлен
    PAID = "paid"          # оплата произведена
    DECLINED = "declined"  # последняя попытка оплаты отклонена


class InvoiceItem(BaseModel):
    code: str = Field(examples=["B01.047.001"])
    name: str = Field(examples=["Приём врача-терапевта"])
    price: float = Field(ge=0, examples=[1500.0])


class Invoice(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    visit_id: UUID
    patient_id: UUID
    items: list[InvoiceItem]
    amount: float
    status: InvoiceStatus
    created_at: datetime
    attempts: int = 0
    paid_at: Optional[datetime] = None
    transaction_id: Optional[str] = None
    decline_reason: Optional[str] = None


class InvoiceCreate(BaseModel):
    visit_id: UUID
    patient_id: UUID
    items: list[InvoiceItem] = Field(min_length=1)


class PayIn(BaseModel):
    card_number: str = Field(pattern=r"^\d{16}$", examples=["2200123456781234"])
