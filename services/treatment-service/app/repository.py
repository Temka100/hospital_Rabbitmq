from app.base_repo import DbRepo, LocalRepo
from app.models import Diagnosis, ExamResult, Prescription
from app.schemas import DiagnosisDB, ExamResultDB, PrescriptionDB


class LocalDiagnosisRepo(LocalRepo[Diagnosis]):
    entity_name = "Диагноз"


class LocalPrescriptionRepo(LocalRepo[Prescription]):
    entity_name = "Назначение"


class LocalExamResultRepo(LocalRepo[ExamResult]):
    entity_name = "Результат обследования"


class DbDiagnosisRepo(DbRepo[Diagnosis]):
    entity_name = "Диагноз"
    orm, model, order_field = DiagnosisDB, Diagnosis, "created_at"


class DbPrescriptionRepo(DbRepo[Prescription]):
    entity_name = "Назначение"
    orm, model, order_field = PrescriptionDB, Prescription, "created_at"


class DbExamResultRepo(DbRepo[ExamResult]):
    entity_name = "Результат обследования"
    orm, model, order_field = ExamResultDB, ExamResult, "completed_at"
