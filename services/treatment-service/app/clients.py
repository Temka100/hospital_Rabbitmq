from uuid import UUID

from app.http_client import call
from app.settings import settings


class ConsultationClient:
    """Синхронный клиент сервиса «Приём пациента»."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url or settings.consultation_url

    def get_visit(self, visit_id: UUID) -> dict:
        # GET /api/visits/{visit_id} -> объект Visit
        return call("GET", f"{self.base_url}/api/visits/{visit_id}")


def get_consultation_client() -> ConsultationClient:
    return ConsultationClient()
