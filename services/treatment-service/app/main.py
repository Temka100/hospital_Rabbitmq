import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import SessionLocal, init_db
from app.errors import register_error_handlers
from app.messaging import start_consumer
from app.repository import DbDiagnosisRepo, DbExamResultRepo, DbPrescriptionRepo
from app.router import router
from app.service import TreatmentService
from app.settings import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def handle_results_ready(data: dict) -> None:
    """diagnostics.results.ready -> результат попадает в медицинскую карту."""
    with SessionLocal() as db:
        TreatmentService(DbDiagnosisRepo(db), DbPrescriptionRepo(db),
                         DbExamResultRepo(db)).on_results_ready(data)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    task = None
    if settings.enable_consumer:
        task = asyncio.create_task(start_consumer(
            "treatment.exam-results", {"diagnostics.results.ready": handle_results_ready}))
    yield
    if task:
        task.cancel()


app = FastAPI(title="Treatment Service – «Лечение»", lifespan=lifespan)
register_error_handlers(app)
app.include_router(router, prefix="/api")
