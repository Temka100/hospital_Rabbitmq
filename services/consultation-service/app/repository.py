from app.base_repo import DbRepo, LocalRepo
from app.models import Visit
from app.schemas import VisitDB


class LocalVisitRepo(LocalRepo[Visit]):
    entity_name = "Визит"


class DbVisitRepo(DbRepo[Visit]):
    entity_name = "Визит"
    orm, model, order_field = VisitDB, Visit, "scheduled_at"
