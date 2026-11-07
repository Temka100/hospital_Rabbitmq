from app.base_repo import DbRepo, LocalRepo
from app.models import Referral
from app.schemas import ReferralDB


class LocalReferralRepo(LocalRepo[Referral]):
    entity_name = "Направление"


class DbReferralRepo(DbRepo[Referral]):
    entity_name = "Направление"
    orm, model, order_field = ReferralDB, Referral, "issued_at"
