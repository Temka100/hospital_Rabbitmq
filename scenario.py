"""Сквозной сценарий «путь пациента» через все 8 микросервисов.

Запуск (после docker compose up):  python scenario.py
Нужна только библиотека requests:   pip install requests
"""
import json
import sys
import time
from datetime import datetime, timedelta

import requests

URL = {
    "verification": "http://localhost:8001/api",
    "doctor": "http://localhost:8002/api",
    "booking": "http://localhost:8003/api",
    "consultation": "http://localhost:8004/api",
    "diagnostics": "http://localhost:8005/api",
    "treatment": "http://localhost:8006/api",
    "hospitalization": "http://localhost:8007/api",
    "payment": "http://localhost:8008/api",
}
STEP = 0


def show(title: str, response: requests.Response, *keys) -> dict:
    global STEP
    STEP += 1
    body = response.json()
    short = {k: body[k] for k in keys} if keys and isinstance(body, dict) else body
    print(f"\n[{STEP:02}] {title}\n     {response.request.method} {response.url} -> "
          f"{response.status_code}\n     {json.dumps(short, ensure_ascii=False, default=str)}")
    return body


def wait_for(title: str, fn, timeout: float = 15):
    """Ожидание результата асинхронной обработки события в RabbitMQ."""
    start = time.time()
    while time.time() - start < timeout:
        result = fn()
        if result:
            print(f"     ✓ {title} (через {time.time() - start:.1f} с)")
            return result
        time.sleep(0.5)
    sys.exit(f"     ✗ {title}: событие не обработано за {timeout} с")


s = int(time.time()) % 1_000_000  # уникальность данных при повторных запусках
start_time = (datetime.now() + timedelta(days=1)).replace(microsecond=0, second=0)

# 1. Верификация
patient = show("Регистрация пациента", requests.post(f"{URL['verification']}/patients", json={
    "full_name": "Иванов Иван Иванович", "birth_date": "1990-05-17",
    "passport": f"4510 {s:06}", "phone": "+79161234567"}), "id", "status")
pid = patient["id"]
show("Привязка полиса ОМС", requests.post(f"{URL['verification']}/patients/{pid}/policy", json={
    "number": "7700123456789012", "valid_until": "2030-12-31", "insurer": "АО «СОГАЗ-Мед»"}),
    "status", "policy_number")

# 2. Подбор врача
doctor = show("Добавление врача", requests.post(f"{URL['doctor']}/doctors", json={
    "full_name": "Петров Пётр Петрович", "specialty": "терапевт", "cabinet": "204"}),
    "id", "specialty")
slot = show("Добавление слота в расписание", requests.post(
    f"{URL['doctor']}/doctors/{doctor['id']}/slots", json={
        "start_time": start_time.isoformat(),
        "end_time": (start_time + timedelta(minutes=30)).isoformat()}), "id", "status")

# 3. Запись на приём (Booking -> REST -> Doctor -> REST -> Verification)
appointment = show("Запись на приём", requests.post(f"{URL['booking']}/appointments", json={
    "patient_id": pid, "slot_id": slot["id"]}), "id", "status")
show("Повторная запись на тот же слот (ожидаем 409)", requests.post(
    f"{URL['booking']}/appointments", json={"patient_id": pid, "slot_id": slot["id"]}))

# 4. Приём пациента: визит создан по событию booking.appointment.created
visit = wait_for("Визит появился в списке регистратора", lambda: [
    v for v in requests.get(f"{URL['consultation']}/visits").json()
    if v["appointment_id"] == appointment["id"]])[0]
vid = visit["id"]
show("Отметка о прибытии", requests.post(f"{URL['consultation']}/visits/{vid}:arrive"), "status")
show("Начало приёма", requests.post(f"{URL['consultation']}/visits/{vid}:start"), "status")

# 5. Лечение: диагноз (Treatment -> REST -> Consultation)
diagnosis = show("Постановка диагноза", requests.post(
    f"{URL['treatment']}/records/{pid}/diagnoses", json={
        "visit_id": vid, "code": "J06.9",
        "description": "Острая инфекция верхних дыхательных путей"}), "id", "code")
show("Назначение лечения", requests.post(f"{URL['treatment']}/records/{pid}/prescriptions", json={
    "diagnosis_id": diagnosis["id"], "drug": "Парацетамол 500 мг",
    "dosage": "по 1 таблетке 3 раза в день", "duration_days": 5}), "id", "drug")

# 6. Диагностика -> событие diagnostics.results.ready -> медкарта
exam = show("Назначение обследования", requests.post(f"{URL['diagnostics']}/examinations", json={
    "patient_id": pid, "visit_id": vid, "doctor_id": doctor["id"],
    "exam_type": "blood_test"}), "id", "status")
show("Лаборант вносит результаты", requests.post(
    f"{URL['diagnostics']}/examinations/{exam['id']}/results", json={
        "result": "Гемоглобин 135 г/л, лейкоциты 9,8×10⁹/л", "lab_assistant": "Сидорова А.В."}),
    "status")
wait_for("Результат попал в медицинскую карту", lambda: requests.get(
    f"{URL['treatment']}/records/{pid}").json()["exam_results"])

# 7. Госпитализация (Hospitalization -> REST -> Treatment)
referral = show("Выдача направления в стационар", requests.post(
    f"{URL['hospitalization']}/referrals", json={
        "patient_id": pid, "diagnosis_id": diagnosis["id"],
        "department": "Терапевтическое отделение",
        "reason": "Необходимо круглосуточное наблюдение"}), "id", "diagnosis_code", "status")
show("Госпитализация", requests.post(f"{URL['hospitalization']}/referrals/{referral['id']}:admit",
                                     json={"ward": "Палата 312"}), "status", "ward")

# 8. Завершение приёма -> событие consultation.visit.completed -> счёт
show("Завершение приёма (платные услуги)", requests.post(
    f"{URL['consultation']}/visits/{vid}:complete", json={"is_oms": False, "services": [
        {"code": "B01.047.001", "name": "Приём врача-терапевта", "price": 1500},
        {"code": "B03.016.002", "name": "Общий анализ крови", "price": 650}]}), "status")
invoice = wait_for("Счёт выставлен", lambda: requests.get(
    f"{URL['payment']}/invoices", params={"patient_id": pid}).json())[0]
show("Оплата картой без средств (отклонена)", requests.post(
    f"{URL['payment']}/invoices/{invoice['id']}:pay", json={"card_number": "2200123456780000"}),
    "status", "decline_reason")
show("Повторная оплата другой картой", requests.post(
    f"{URL['payment']}/invoices/{invoice['id']}:pay", json={"card_number": "2200123456781234"}),
    "status", "amount", "transaction_id")

# 9. Отмена записи -> событие booking.appointment.cancelled -> слот свободен
slot2 = requests.post(f"{URL['doctor']}/doctors/{doctor['id']}/slots", json={
    "start_time": (start_time + timedelta(hours=1)).isoformat(),
    "end_time": (start_time + timedelta(hours=1, minutes=30)).isoformat()}).json()
app2 = show("Вторая запись на приём", requests.post(f"{URL['booking']}/appointments", json={
    "patient_id": pid, "slot_id": slot2["id"]}), "id", "status")
show("Отмена записи", requests.post(f"{URL['booking']}/appointments/{app2['id']}:cancel"), "status")
wait_for("Слот снова свободен", lambda: any(
    x["id"] == slot2["id"] for x in requests.get(
        f"{URL['doctor']}/doctors/{doctor['id']}/slots", params={"free_only": True}).json()))

print("\nСценарий выполнен успешно: все 8 сервисов взаимодействуют корректно.")
