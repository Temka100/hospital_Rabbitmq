# Больница — микросервисы (ПР 5–8, ИКБО-66-23)

## Состав

| Сервис | Порт | Контекст | Автор |
|---|---|---|---|
| verification-service | 8001 | Верификация | Смирнов А.Ю. |
| doctor-service | 8002 | Подбор врача | Смирнов А.Ю. |
| booking-service | 8003 | Запись на приём | Панин А.Р. |
| consultation-service | 8004 | Приём пациента | Панин А.Р. |
| diagnostics-service | 8005 | Диагностика | Силютин Н.С. |
| treatment-service | 8006 | Лечение | Силютин Н.С. |
| hospitalization-service | 8007 | Госпитализация | Лобачев Е.К. |
| payment-service | 8008 | Оплата | Лобачев Е.К. |

PostgreSQL — порт 5432 (по базе на сервис), RabbitMQ — 5672, веб-интерфейс http://localhost:15672 (guest / guest).

## Запуск всей системы (ПР 7)

```bash
docker compose up --build -d
docker compose ps
```

Swagger каждого сервиса: http://localhost:800N/docs (N = 1…8).

Сквозной сценарий «путь пациента» через все 8 сервисов:

```bash
pip install requests
python scenario.py
```

## Тесты (ПР 8)

Внутри контейнера (Python на компьютере не нужен):

```bash
docker compose exec booking-service pytest
```

Или локально:

```bash
cd services/booking-service
pip install -r requirements.txt
pytest
```

## ПР 5 — скрипты RabbitMQ

```bash
pip install pika
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:3-management
cd pr5/variant1_smirnov
python receiver.py     # в первом терминале
python sender.py       # во втором терминале
```

Для учебного сервера кафедры: `set RABBIT_HOST=51.250.26.59` и `set RABBIT_PASS=guest123` (Windows) или `export ...` (Linux/macOS).

## Остановка

```bash
docker compose down        # остановить
docker compose down -v     # остановить и удалить данные БД
```
