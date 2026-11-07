from app.base_repo import DbRepo, LocalRepo
from app.models import Appointment
from app.schemas import AppointmentDB


class LocalAppointmentRepo(LocalRepo[Appointment]):
    entity_name = "Запись"


class DbAppointmentRepo(DbRepo[Appointment]):
    entity_name = "Запись"
    orm, model, order_field = AppointmentDB, Appointment, "start_time"
