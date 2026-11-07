from uuid import UUID

from app.http_client import call
from app.settings import settings


class DoctorClient:
    """Синхронный клиент сервиса «Подбор врача»."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url or settings.doctor_url

    def reserve_slot(self, slot_id: UUID, patient_id: UUID) -> dict:
        # POST /api/slots/{slot_id}:reserve -> объект Slot
        return call("POST", f"{self.base_url}/api/slots/{slot_id}:reserve",
                    json={"patient_id": str(patient_id)})


def get_doctor_client() -> DoctorClient:
    return DoctorClient()
