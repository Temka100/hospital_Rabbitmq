from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.errors import register_error_handlers
from app.logging_config import RequestIdMiddleware, setup_logging
from app.metrics import instrument
from app.router import router
from app.settings import settings

setup_logging(settings.service_name)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield  # сервис публикует diagnostics.results.ready, сам ни на что не подписан


app = FastAPI(title="Diagnostics Service – «Диагностика»", lifespan=lifespan)
app.add_middleware(RequestIdMiddleware)
instrument(app, settings.service_name)
register_error_handlers(app)
app.include_router(router, prefix="/api")
