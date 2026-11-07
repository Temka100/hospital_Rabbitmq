from app.base_repo import DbRepo, LocalRepo
from app.models import Doctor, Slot
from app.schemas import DoctorDB, SlotDB


class LocalDoctorRepo(LocalRepo[Doctor]):
    entity_name = "Врач"


class LocalSlotRepo(LocalRepo[Slot]):
    entity_name = "Слот"


class DbDoctorRepo(DbRepo[Doctor]):
    entity_name = "Врач"
    orm, model, order_field = DoctorDB, Doctor, "full_name"


class DbSlotRepo(DbRepo[Slot]):
    entity_name = "Слот"
    orm, model, order_field = SlotDB, Slot, "start_time"
