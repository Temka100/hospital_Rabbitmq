from datetime import datetime
from uuid import UUID, uuid4

from app.errors import BusinessRuleError, ConflictError, NotFoundError
from app.models import (Diagnosis, DiagnosisCreate, ExamResult, MedicalRecord,
                        Prescription, PrescriptionCreate)


class TreatmentService:
    def __init__(self, diagnoses, prescriptions, exam_results, consultation=None) -> None:
        self.diagnoses = diagnoses
        self.prescriptions = prescriptions
        self.exam_results = exam_results
        self.consultation = consultation

    def get_record(self, patient_id: UUID) -> MedicalRecord:
        return MedicalRecord(
            patient_id=patient_id,
            diagnoses=self.diagnoses.list(patient_id=patient_id),
            prescriptions=self.prescriptions.list(patient_id=patient_id),
            exam_results=self.exam_results.list(patient_id=patient_id))

    def make_diagnosis(self, patient_id: UUID, data: DiagnosisCreate) -> Diagnosis:
        # синхронный вызов «Приёма пациента»: диагноз ставится только на идущем приёме
        visit = self.consultation.get_visit(data.visit_id)
        if UUID(visit["patient_id"]) != patient_id:
            raise BusinessRuleError("Визит относится к другому пациенту")
        if visit["status"] != "in_progress":
            raise ConflictError("Диагноз можно поставить только во время приёма")
        diagnosis = Diagnosis(id=uuid4(), patient_id=patient_id,
                              doctor_id=UUID(visit["doctor_id"]),
                              created_at=datetime.now(), **data.model_dump())
        return self.diagnoses.add(diagnosis)

    def get_diagnosis(self, patient_id: UUID, diagnosis_id: UUID) -> Diagnosis:
        diagnosis = self.diagnoses.get(diagnosis_id)
        if diagnosis.patient_id != patient_id:  # врачебная тайна: чужой диагноз не отдаём
            raise NotFoundError(f"Диагноз {diagnosis_id} не найден у пациента")
        return diagnosis

    def prescribe(self, patient_id: UUID, data: PrescriptionCreate) -> Prescription:
        self.get_diagnosis(patient_id, data.diagnosis_id)
        prescription = Prescription(id=uuid4(), patient_id=patient_id,
                                    created_at=datetime.now(), **data.model_dump())
        return self.prescriptions.add(prescription)

    # --- обработчик события diagnostics.results.ready ----------------------
    def on_results_ready(self, data: dict) -> ExamResult:
        exam_id = UUID(data["examination_id"])
        existing = self.exam_results.list(id=exam_id)
        if existing:  # идемпотентность
            return existing[0]
        result = ExamResult(id=exam_id, patient_id=UUID(data["patient_id"]),
                            visit_id=UUID(data["visit_id"]), exam_type=data["exam_type"],
                            result=data["result"],
                            completed_at=datetime.fromisoformat(data["completed_at"]))
        return self.exam_results.add(result)
