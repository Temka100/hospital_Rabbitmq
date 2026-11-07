from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from app.errors import ConflictError
from app.models import Appointment, AppointmentCreate, AppointmentStatus


class BookingService:
    def __init__(self, repo, doctor_client=None, publisher=None) -> None:
        self.repo = repo
        self.doctors = doctor_client
        self.publisher = publisher

    def book(self, data: AppointmentCreate) -> Appointment:
        # синхронно резервируем слот в «Подборе врача»: там проверяется
        # занятость слота и допуск пациента (через «Верификацию»)
        slot = self.doctors.reserve_slot(data.slot_id, data.patient_id)
        appointment = Appointment(
            id=uuid4(), patient_id=data.patient_id, slot_id=data.slot_id,
            doctor_id=UUID(slot["doctor_id"]),
            start_time=datetime.fromisoformat(slot["start_time"]),
            status=AppointmentStatus.BOOKED, created_at=datetime.now())
        self.repo.add(appointment)
        self.publisher.publish("booking.appointment.created", {
            "appointment_id": str(appointment.id),
            "patient_id": str(appointment.patient_id),
            "doctor_id": str(appointment.doctor_id),
            "slot_id": str(appointment.slot_id),
            "start_time": appointment.start_time.isoformat(),
        })
        return appointment

    def get(self, appointment_id: UUID) -> Appointment:
        return self.repo.get(appointment_id)

    def list(self, patient_id: Optional[UUID], status: Optional[AppointmentStatus]
             ) -> list[Appointment]:
        return self.repo.list(patient_id=patient_id, status=status)

    def cancel(self, appointment_id: UUID) -> Appointment:
        appointment = self.repo.get(appointment_id)
        if appointment.status == AppointmentStatus.CANCELLED:
            raise ConflictError("Запись уже отменена")
        if appointment.start_time <= datetime.now():
            raise ConflictError("Нельзя отменить запись после начала приёма")
        appointment.status = AppointmentStatus.CANCELLED
        appointment.cancelled_at = datetime.now()
        self.repo.save(appointment)
        self.publisher.publish("booking.appointment.cancelled", {
            "appointment_id": str(appointment.id),
            "patient_id": str(appointment.patient_id),
            "slot_id": str(appointment.slot_id),
            "cancelled_at": appointment.cancelled_at.isoformat(),
        })
        return appointment
