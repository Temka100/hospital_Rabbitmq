from app.base_repo import DbRepo, LocalRepo
from app.models import Examination
from app.schemas import ExaminationDB


class LocalExaminationRepo(LocalRepo[Examination]):
    entity_name = "Обследование"


class DbExaminationRepo(DbRepo[Examination]):
    entity_name = "Обследование"
    orm, model, order_field = ExaminationDB, Examination, "assigned_at"
