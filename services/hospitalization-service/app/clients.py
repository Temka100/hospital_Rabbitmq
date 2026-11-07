from uuid import UUID

from app.http_client import call
from app.settings import settings


class TreatmentClient:
    """Синхронный клиент сервиса «Лечение»."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url or settings.treatment_url

    def get_diagnosis(self, patient_id: UUID, diagnosis_id: UUID) -> dict:
        # GET /api/records/{patient_id}/diagnoses/{diagnosis_id} -> объект Diagnosis
        return call("GET", f"{self.base_url}/api/records/{patient_id}/diagnoses/{diagnosis_id}")


def get_treatment_client() -> TreatmentClient:
    return TreatmentClient()
