from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.clients import ConsultationClient, get_consultation_client
from app.database import get_db
from app.models import (Diagnosis, DiagnosisCreate, MedicalRecord, Prescription,
                        PrescriptionCreate)
from app.repository import DbDiagnosisRepo, DbExamResultRepo, DbPrescriptionRepo
from app.service import TreatmentService

router = APIRouter(prefix="/records", tags=["Medical records"])


def get_service(db: Session = Depends(get_db),
                consultation: ConsultationClient = Depends(get_consultation_client)
                ) -> TreatmentService:
    return TreatmentService(DbDiagnosisRepo(db), DbPrescriptionRepo(db),
                            DbExamResultRepo(db), consultation)


@router.get("/{patient_id}")
def get_record(patient_id: UUID, service: TreatmentService = Depends(get_service)
               ) -> MedicalRecord:
    return service.get_record(patient_id)


@router.post("/{patient_id}/diagnoses", status_code=201)
def make_diagnosis(patient_id: UUID, data: DiagnosisCreate,
                   service: TreatmentService = Depends(get_service)) -> Diagnosis:
    return service.make_diagnosis(patient_id, data)


@router.get("/{patient_id}/diagnoses/{diagnosis_id}")
def get_diagnosis(patient_id: UUID, diagnosis_id: UUID,
                  service: TreatmentService = Depends(get_service)) -> Diagnosis:
    return service.get_diagnosis(patient_id, diagnosis_id)


@router.post("/{patient_id}/prescriptions", status_code=201)
def prescribe(patient_id: UUID, data: PrescriptionCreate,
              service: TreatmentService = Depends(get_service)) -> Prescription:
    return service.prescribe(patient_id, data)
