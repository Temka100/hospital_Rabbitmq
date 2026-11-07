from app.base_repo import DbRepo, LocalRepo
from app.models import Invoice
from app.schemas import InvoiceDB


class LocalInvoiceRepo(LocalRepo[Invoice]):
    entity_name = "Счёт"


class DbInvoiceRepo(DbRepo[Invoice]):
    entity_name = "Счёт"
    orm, model, order_field = InvoiceDB, Invoice, "created_at"
