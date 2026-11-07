from uuid import UUID

from app.http_client import call
from app.settings import settings


class VerificationClient:
    """Синхронный клиент сервиса «Верификация»."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url or settings.verification_url

    def check_access(self, patient_id: UUID) -> dict:
        # GET /api/patients/{id}/access -> {"patient_id", "allowed", "reason"}
        return call("GET", f"{self.base_url}/api/patients/{patient_id}/access")


def get_verification_client() -> VerificationClient:
    return VerificationClient()
