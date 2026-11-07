from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from app.errors import BusinessRuleError, ConflictError, NotFoundError
from app.models import AdmitIn, Referral, ReferralCreate, ReferralStatus


class HospitalizationService:
    def __init__(self, repo, treatment=None) -> None:
        self.repo = repo
        self.treatment = treatment

    def issue_referral(self, data: ReferralCreate) -> Referral:
        # синхронный вызов «Лечения»: направление выдаётся только по поставленному диагнозу
        try:
            diagnosis = self.treatment.get_diagnosis(data.patient_id, data.diagnosis_id)
        except NotFoundError:
            raise BusinessRuleError("Диагноз не найден в медицинской карте пациента")
        # бизнес-правило: не более одного активного направления у пациента
        if self.repo.list(patient_id=data.patient_id, status=ReferralStatus.ISSUED):
            raise ConflictError("У пациента уже есть невыполненное направление")
        referral = Referral(id=uuid4(), diagnosis_code=diagnosis["code"],
                            status=ReferralStatus.ISSUED, issued_at=datetime.now(),
                            **data.model_dump())
        return self.repo.add(referral)

    def get(self, referral_id: UUID) -> Referral:
        return self.repo.get(referral_id)

    def list(self, patient_id: Optional[UUID], status: Optional[ReferralStatus]
             ) -> list[Referral]:
        return self.repo.list(patient_id=patient_id, status=status)

    def admit(self, referral_id: UUID, data: AdmitIn) -> Referral:
        referral = self.repo.get(referral_id)
        if referral.status != ReferralStatus.ISSUED:
            raise ConflictError("Пациент по этому направлению уже госпитализирован")
        referral.status = ReferralStatus.ADMITTED
        referral.ward = data.ward
        referral.admitted_at = datetime.now()
        return self.repo.save(referral)
