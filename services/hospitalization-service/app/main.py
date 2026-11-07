import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.errors import register_error_handlers
from app.router import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Hospitalization Service – «Госпитализация»", lifespan=lifespan)
register_error_handlers(app)
app.include_router(router, prefix="/api")
