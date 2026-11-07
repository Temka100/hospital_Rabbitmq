from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from app.errors import BusinessRuleError, ConflictError, ForbiddenError
from app.models import Doctor, DoctorCreate, Slot, SlotCreate, SlotStatus


class DoctorService:
    def __init__(self, doctor_repo, slot_repo, verification=None) -> None:
        self.doctors = doctor_repo
        self.slots = slot_repo
        self.verification = verification

    # --- врачи -------------------------------------------------------------
    def create_doctor(self, data: DoctorCreate) -> Doctor:
        doctor = Doctor(id=uuid4(), created_at=datetime.now(), **data.model_dump())
        return self.doctors.add(doctor)

    def list_doctors(self, specialty: Optional[str], offset: int, count: int) -> list[Doctor]:
        return self.doctors.list(offset=offset, limit=count, specialty=specialty)

    # --- расписание -------------------------------------------------------
    def add_slot(self, doctor_id: UUID, data: SlotCreate) -> Slot:
        self.doctors.get(doctor_id)  # 404, если врача нет
        if data.end_time <= data.start_time:
            raise BusinessRuleError("Время окончания должно быть позже времени начала")
        for s in self.slots.list(doctor_id=doctor_id):
            if data.start_time < s.end_time and s.start_time < data.end_time:
                raise ConflictError("Слот пересекается с уже существующим")
        slot = Slot(id=uuid4(), doctor_id=doctor_id, status=SlotStatus.FREE,
                    **data.model_dump())
        return self.slots.add(slot)

    def list_slots(self, doctor_id: UUID, free_only: bool) -> list[Slot]:
        self.doctors.get(doctor_id)
        status = SlotStatus.FREE if free_only else None
        return self.slots.list(doctor_id=doctor_id, status=status)

    def reserve_slot(self, slot_id: UUID, patient_id: UUID) -> Slot:
        slot = self.slots.get(slot_id)
        if slot.status != SlotStatus.FREE:
            raise ConflictError("Слот уже занят")  # защита от двойной записи
        # синхронный вызов сервиса «Верификация»: допущен ли пациент
        access = self.verification.check_access(patient_id)
        if not access["allowed"]:
            raise ForbiddenError(f"Пациент не допущен к записи: {access.get('reason')}")
        slot.status = SlotStatus.RESERVED
        slot.patient_id = patient_id
        return self.slots.save(slot)

    # --- обработчик события «Запись отменена» ------------------------------
    def release_slot(self, slot_id: UUID) -> Slot:
        slot = self.slots.get(slot_id)
        slot.status = SlotStatus.FREE
        slot.patient_id = None
        return self.slots.save(slot)

    def on_appointment_cancelled(self, data: dict) -> None:
        self.release_slot(UUID(data["slot_id"]))
