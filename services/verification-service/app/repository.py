from app.base_repo import DbRepo, LocalRepo
from app.models import Patient
from app.schemas import PatientDB


class LocalPatientRepo(LocalRepo[Patient]):
    """Хранение пациентов в памяти – для unit-тестов."""
    entity_name = "Пациент"


class DbPatientRepo(DbRepo[Patient]):
    """Хранение пациентов в PostgreSQL."""
    entity_name = "Пациент"
    orm = PatientDB
    model = Patient
    order_field = "created_at"
