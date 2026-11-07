from datetime import date, datetime
from uuid import UUID, uuid4

from app.errors import ConflictError
from app.models import AccessOut, Patient, PatientCreate, PatientStatus, PolicyIn


class OmsRegistryClient:
    """Адаптер внешнего реестра полисов ОМС.

    В учебной реализации реестр эмулируется: полис недействителен,
    если истёк срок или номер начинается с 0000 (нет в реестре).
    """

    def check_policy(self, number: str, valid_until: date) -> tuple[bool, str | None]:
        if valid_until < date.today():
            return False, "Срок действия полиса истёк"
        if number.startswith("0000"):
            return False, "Полис не найден в реестре ОМС"
        return True, None


class VerificationService:
    def __init__(self, repo, registry: OmsRegistryClient | None = None) -> None:
        self.repo = repo
        self.registry = registry or OmsRegistryClient()

    def register_patient(self, data: PatientCreate) -> Patient:
        # бизнес-правило: один паспорт – одна учётная запись
        if self.repo.list(passport=data.passport):
            raise ConflictError("Пациент с таким паспортом уже зарегистрирован")
        patient = Patient(id=uuid4(), status=PatientStatus.REGISTERED,
                          created_at=datetime.now(), **data.model_dump())
        return self.repo.add(patient)

    def get_patient(self, patient_id: UUID) -> Patient:
        return self.repo.get(patient_id)

    def attach_policy(self, patient_id: UUID, policy: PolicyIn) -> Patient:
        patient = self.repo.get(patient_id)
        valid, reason = self.registry.check_policy(policy.number, policy.valid_until)
        patient.policy_number = policy.number
        patient.policy_valid_until = policy.valid_until
        patient.insurer = policy.insurer
        patient.status = PatientStatus.VERIFIED if valid else PatientStatus.REJECTED
        patient.reject_reason = reason
        return self.repo.save(patient)

    def check_access(self, patient_id: UUID) -> AccessOut:
        patient = self.repo.get(patient_id)
        if patient.status == PatientStatus.VERIFIED:
            return AccessOut(patient_id=patient_id, allowed=True)
        reason = patient.reject_reason or "Полис ОМС не подтверждён"
        return AccessOut(patient_id=patient_id, allowed=False, reason=reason)
