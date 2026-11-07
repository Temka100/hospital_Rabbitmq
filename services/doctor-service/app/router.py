from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.clients import VerificationClient, get_verification_client
from app.database import get_db
from app.models import Doctor, DoctorCreate, ReserveIn, Slot, SlotCreate
from app.repository import DbDoctorRepo, DbSlotRepo
from app.service import DoctorService

router = APIRouter(tags=["Doctors"])


def get_service(db: Session = Depends(get_db),
                verification: VerificationClient = Depends(get_verification_client)
                ) -> DoctorService:
    return DoctorService(DbDoctorRepo(db), DbSlotRepo(db), verification)


@router.post("/doctors", status_code=201)
def create_doctor(data: DoctorCreate, service: DoctorService = Depends(get_service)) -> Doctor:
    return service.create_doctor(data)


@router.get("/doctors")
def list_doctors(specialty: Optional[str] = None,
                 offset: int = Query(0, ge=0), count: int = Query(20, ge=1, le=100),
                 service: DoctorService = Depends(get_service)) -> list[Doctor]:
    return service.list_doctors(specialty, offset, count)


@router.post("/doctors/{doctor_id}/slots", status_code=201)
def add_slot(doctor_id: UUID, data: SlotCreate,
             service: DoctorService = Depends(get_service)) -> Slot:
    return service.add_slot(doctor_id, data)


@router.get("/doctors/{doctor_id}/slots")
def list_slots(doctor_id: UUID, free_only: bool = False,
               service: DoctorService = Depends(get_service)) -> list[Slot]:
    return service.list_slots(doctor_id, free_only)


@router.post("/slots/{slot_id}:reserve")
def reserve_slot(slot_id: UUID, data: ReserveIn,
                 service: DoctorService = Depends(get_service)) -> Slot:
    return service.reserve_slot(slot_id, data.patient_id)
