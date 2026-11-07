import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import SessionLocal, init_db
from app.errors import register_error_handlers
from app.messaging import start_consumer
from app.repository import DbInvoiceRepo
from app.router import router
from app.service import PaymentService
from app.settings import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def handle_visit_completed(data: dict) -> None:
    """consultation.visit.completed -> выставить счёт за платные услуги."""
    with SessionLocal() as db:
        PaymentService(DbInvoiceRepo(db)).on_visit_completed(data)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    task = None
    if settings.enable_consumer:
        task = asyncio.create_task(start_consumer(
            "payment.visits", {"consultation.visit.completed": handle_visit_completed}))
    yield
    if task:
        task.cancel()


app = FastAPI(title="Payment Service – «Оплата»", lifespan=lifespan)
register_error_handlers(app)
app.include_router(router, prefix="/api")
