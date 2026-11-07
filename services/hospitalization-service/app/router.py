from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.clients import TreatmentClient, get_treatment_client
from app.database import get_db
from app.models import AdmitIn, Referral, ReferralCreate, ReferralStatus
from app.repository import DbReferralRepo
from app.service import HospitalizationService

router = APIRouter(prefix="/referrals", tags=["Referrals"])


def get_service(db: Session = Depends(get_db),
                treatment: TreatmentClient = Depends(get_treatment_client)
                ) -> HospitalizationService:
    return HospitalizationService(DbReferralRepo(db), treatment)


@router.post("", status_code=201)
def issue_referral(data: ReferralCreate,
                   service: HospitalizationService = Depends(get_service)) -> Referral:
    return service.issue_referral(data)


@router.get("")
def list_referrals(patient_id: Optional[UUID] = None, status: Optional[ReferralStatus] = None,
                   service: HospitalizationService = Depends(get_service)) -> list[Referral]:
    return service.list(patient_id, status)


@router.get("/{referral_id}")
def get_referral(referral_id: UUID,
                 service: HospitalizationService = Depends(get_service)) -> Referral:
    return service.get(referral_id)


@router.post("/{referral_id}:admit")
def admit(referral_id: UUID, data: AdmitIn,
          service: HospitalizationService = Depends(get_service)) -> Referral:
    return service.admit(referral_id, data)
