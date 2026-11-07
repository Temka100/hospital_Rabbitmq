import os
import sys

import pika

HOST = os.getenv("RABBIT_HOST", "localhost")
USER, PASSWORD = os.getenv("RABBIT_USER", "guest"), os.getenv("RABBIT_PASS", "guest")
EXCHANGE = "ikbo-66-23_panin_direct"

MESSAGES = [
    ("appointment.created", "Запись"),      # 6 символов -> 6 с
    ("appointment.cancelled", "Отмена"),    # 6 символов -> 6 с
    ("appointment.created", "Приём"),       # 5 символов -> 5 с
    ("appointment.moved", "Перенос"),       # нет привязки с таким ключом – не попадёт
]

connection = pika.BlockingConnection(pika.ConnectionParameters(
    HOST, 5672, credentials=pika.PlainCredentials(USER, PASSWORD)))
channel = connection.channel()
channel.exchange_declare(exchange=EXCHANGE, exchange_type="direct", durable=True)

for routing_key, body in MESSAGES if len(sys.argv) < 3 else [(sys.argv[1], sys.argv[2])]:
    channel.basic_publish(
        exchange=EXCHANGE, routing_key=routing_key, body=body.encode(),
        # сообщение сохраняется на диск и переживает перезапуск брокера
        properties=pika.BasicProperties(delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE))
    print(f" [x] SENT {routing_key!r}: {body} (длина {len(body)})")

connection.close()
