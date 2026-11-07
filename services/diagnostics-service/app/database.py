import logging
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.settings import settings

log = logging.getLogger(__name__)

_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(retries: int = 10) -> None:
    """Создаёт таблицы. Повторяет попытки, пока БД не станет доступна."""
    from app import schemas  # noqa: F401  регистрирует ORM-модели в Base

    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception as exc:  # БД ещё не запустилась
            log.warning("БД недоступна (попытка %s/%s): %s", attempt, retries, exc)
            time.sleep(3)
    raise RuntimeError("Не удалось подключиться к базе данных")
