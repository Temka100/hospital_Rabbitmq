"""Вариант 4 (Лобачев Е.К.): очередь, сохраняемая при перезапуске брокера,
обменник direct, задержка = число, передаваемое в теле сообщения.  ПОСТАВЩИК."""
import os
import sys

import pika

HOST = os.getenv("RABBIT_HOST", "localhost")
USER, PASSWORD = os.getenv("RABBIT_USER", "guest"), os.getenv("RABBIT_PASS", "guest")
EXCHANGE = "ikbo-66-23_lobachev_direct"

# тело сообщения – число секунд обработки
MESSAGES = [
    ("payment.success", "2"),
    ("payment.error", "4"),
    ("payment.success", "1"),
    ("payment.error", "3"),
]

connection = pika.BlockingConnection(pika.ConnectionParameters(
    HOST, 5672, credentials=pika.PlainCredentials(USER, PASSWORD)))
channel = connection.channel()
channel.exchange_declare(exchange=EXCHANGE, exchange_type="direct", durable=True)

for routing_key, body in MESSAGES if len(sys.argv) < 3 else [(sys.argv[1], sys.argv[2])]:
    channel.basic_publish(
        exchange=EXCHANGE, routing_key=routing_key, body=body.encode(),
        properties=pika.BasicProperties(delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE))
    print(f" [x] SENT {routing_key!r}: {body}")

connection.close()
