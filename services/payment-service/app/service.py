from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from app.errors import ConflictError
from app.models import Invoice, InvoiceCreate, InvoiceItem, InvoiceStatus


class PaymentService:
    def __init__(self, repo, gateway=None) -> None:
        self.repo = repo
        self.gateway = gateway

    def create_invoice(self, data: InvoiceCreate) -> Invoice:
        # бизнес-правило: по одному визиту – один счёт
        if self.repo.list(visit_id=data.visit_id):
            raise ConflictError("Счёт по этому визиту уже выставлен")
        amount = round(sum(i.price for i in data.items), 2)
        invoice = Invoice(id=uuid4(), amount=amount, status=InvoiceStatus.ISSUED,
                          created_at=datetime.now(), **data.model_dump())
        return self.repo.add(invoice)

    def get(self, invoice_id: UUID) -> Invoice:
        return self.repo.get(invoice_id)

    def list(self, patient_id: Optional[UUID], status: Optional[InvoiceStatus]
             ) -> list[Invoice]:
        return self.repo.list(patient_id=patient_id, status=status)

    def pay(self, invoice_id: UUID, card_number: str) -> Invoice:
        invoice = self.repo.get(invoice_id)
        if invoice.status == InvoiceStatus.PAID:
            raise ConflictError("Счёт уже оплачен")
        invoice.attempts += 1
        result = self.gateway.charge(card_number, invoice.amount)  # внешняя система
        if result["success"]:
            invoice.status = InvoiceStatus.PAID
            invoice.paid_at = datetime.now()
            invoice.transaction_id = result["transaction_id"]
            invoice.decline_reason = None
        else:
            invoice.status = InvoiceStatus.DECLINED
            invoice.decline_reason = result["reason"]
        return self.repo.save(invoice)

    # --- обработчик события consultation.visit.completed -------------------
    def on_visit_completed(self, data: dict) -> Optional[Invoice]:
        if data["is_oms"] or not data["services"]:
            return None  # приём по ОМС оплаты не требует
        if self.repo.list(visit_id=UUID(data["visit_id"])):
            return None  # идемпотентность: счёт уже выставлен
        return self.create_invoice(InvoiceCreate(
            visit_id=UUID(data["visit_id"]), patient_id=UUID(data["patient_id"]),
            items=[InvoiceItem(**s) for s in data["services"]]))
