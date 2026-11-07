from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.gateway import PaymentGateway, get_gateway
from app.models import Invoice, InvoiceCreate, InvoiceStatus, PayIn
from app.repository import DbInvoiceRepo
from app.service import PaymentService

router = APIRouter(prefix="/invoices", tags=["Invoices"])


def get_service(db: Session = Depends(get_db),
                gateway: PaymentGateway = Depends(get_gateway)) -> PaymentService:
    return PaymentService(DbInvoiceRepo(db), gateway)


@router.post("", status_code=201)
def create_invoice(data: InvoiceCreate,
                   service: PaymentService = Depends(get_service)) -> Invoice:
    return service.create_invoice(data)


@router.get("")
def list_invoices(patient_id: Optional[UUID] = None, status: Optional[InvoiceStatus] = None,
                  service: PaymentService = Depends(get_service)) -> list[Invoice]:
    return service.list(patient_id, status)


@router.get("/{invoice_id}")
def get_invoice(invoice_id: UUID, service: PaymentService = Depends(get_service)) -> Invoice:
    return service.get(invoice_id)


@router.post("/{invoice_id}:pay")
def pay(invoice_id: UUID, data: PayIn,
        service: PaymentService = Depends(get_service)) -> Invoice:
    return service.pay(invoice_id, data.card_number)
