from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AccessOut, Patient, PatientCreate, PolicyIn
from app.repository import DbPatientRepo
from app.service import VerificationService

router = APIRouter(prefix="/patients", tags=["Patients"])


def get_service(db: Session = Depends(get_db)) -> VerificationService:
    return VerificationService(DbPatientRepo(db))


@router.post("", status_code=201)
def register_patient(data: PatientCreate,
                     service: VerificationService = Depends(get_service)) -> Patient:
    return service.register_patient(data)


@router.get("/{patient_id}")
def get_patient(patient_id: UUID,
                service: VerificationService = Depends(get_service)) -> Patient:
    return service.get_patient(patient_id)


@router.post("/{patient_id}/policy")
def attach_policy(patient_id: UUID, policy: PolicyIn,
                  service: VerificationService = Depends(get_service)) -> Patient:
    return service.attach_policy(patient_id, policy)


@router.get("/{patient_id}/access")
def check_access(patient_id: UUID,
                 service: VerificationService = Depends(get_service)) -> AccessOut:
    return service.check_access(patient_id)
