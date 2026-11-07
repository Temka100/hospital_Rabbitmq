from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.clients import DoctorClient, get_doctor_client
from app.database import get_db
from app.messaging import EventPublisher, get_publisher
from app.models import Appointment, AppointmentCreate, AppointmentStatus
from app.repository import DbAppointmentRepo
from app.service import BookingService

router = APIRouter(prefix="/appointments", tags=["Appointments"])


def get_service(db: Session = Depends(get_db),
                doctors: DoctorClient = Depends(get_doctor_client),
                publisher: EventPublisher = Depends(get_publisher)) -> BookingService:
    return BookingService(DbAppointmentRepo(db), doctors, publisher)


@router.post("", status_code=201)
def book(data: AppointmentCreate, service: BookingService = Depends(get_service)) -> Appointment:
    return service.book(data)


@router.get("")
def list_appointments(patient_id: Optional[UUID] = None,
                      status: Optional[AppointmentStatus] = None,
                      service: BookingService = Depends(get_service)) -> list[Appointment]:
    return service.list(patient_id, status)


@router.get("/{appointment_id}")
def get_appointment(appointment_id: UUID,
                    service: BookingService = Depends(get_service)) -> Appointment:
    return service.get(appointment_id)


@router.post("/{appointment_id}:cancel")
def cancel(appointment_id: UUID, service: BookingService = Depends(get_service)) -> Appointment:
    return service.cancel(appointment_id)
