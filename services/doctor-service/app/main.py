import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import SessionLocal, init_db
from app.errors import register_error_handlers
from app.logging_config import RequestIdMiddleware, setup_logging
from app.metrics import instrument
from app.messaging import start_consumer
from app.repository import DbDoctorRepo, DbSlotRepo
from app.router import router
from app.service import DoctorService
from app.settings import settings

setup_logging(settings.service_name)


def handle_appointment_cancelled(data: dict) -> None:
    """booking.appointment.cancelled -> освободить слот врача."""
    with SessionLocal() as db:
        DoctorService(DbDoctorRepo(db), DbSlotRepo(db)).on_appointment_cancelled(data)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    task = None
    if settings.enable_consumer:
        task = asyncio.create_task(start_consumer(
            "doctor.slot-release",
            {"booking.appointment.cancelled": handle_appointment_cancelled}))
    yield
    if task:
        task.cancel()


app = FastAPI(title="Doctor Service – «Подбор врача»", lifespan=lifespan)
app.add_middleware(RequestIdMiddleware)
instrument(app, settings.service_name)
register_error_handlers(app)
app.include_router(router, prefix="/api")
