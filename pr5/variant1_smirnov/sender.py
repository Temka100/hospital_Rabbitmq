import os
import sys

import pika

HOST = os.getenv("RABBIT_HOST", "localhost")
USER, PASSWORD = os.getenv("RABBIT_USER", "guest"), os.getenv("RABBIT_PASS", "guest")
EXCHANGE = "ikbo-66-23_smirnov_topic"

# ключ маршрутизации: <контекст>.<сущность>.<событие>
MESSAGES = [
    ("booking.appointment.created", "Пациент записан к терапевту..."),        # 3 точки -> 3 с
    ("booking.appointment.cancelled", "Запись отменена, слот свободен."),    # 1 точка  -> 1 с
    ("doctor.slot.cancelled", "Врач отменил приём....."),                   # 5 точек -> 5 с
    ("diagnostics.results.ready", "Результаты анализов готовы.."),          # не попадёт в очередь
]

connection = pika.BlockingConnection(pika.ConnectionParameters(
    HOST, 5672, credentials=pika.PlainCredentials(USER, PASSWORD)))
channel = connection.channel()
channel.exchange_declare(exchange=EXCHANGE, exchange_type="topic")

for routing_key, body in MESSAGES if len(sys.argv) < 3 else [(sys.argv[1], sys.argv[2])]:
    channel.basic_publish(exchange=EXCHANGE, routing_key=routing_key, body=body.encode())
    print(f" [x] SENT {routing_key!r}: {body} (точек: {body.count('.')})")

connection.close()
