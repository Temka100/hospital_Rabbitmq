import os
import sys

import pika

HOST = os.getenv("RABBIT_HOST", "localhost")
USER, PASSWORD = os.getenv("RABBIT_USER", "guest"), os.getenv("RABBIT_PASS", "guest")
EXCHANGE = "ikbo-66-23_silyutin_fanout"

MESSAGES = [
    "Результаты анализа крови готовы",
    "Результаты УЗИ готовы",
    "Результаты ЭКГ готовы",
]

connection = pika.BlockingConnection(pika.ConnectionParameters(
    HOST, 5672, credentials=pika.PlainCredentials(USER, PASSWORD)))
channel = connection.channel()
channel.exchange_declare(exchange=EXCHANGE, exchange_type="fanout")

for body in MESSAGES if len(sys.argv) < 2 else [sys.argv[1]]:
    # fanout рассылает сообщение во все привязанные очереди – ключ не нужен
    channel.basic_publish(exchange=EXCHANGE, routing_key="", body=body.encode())
    print(f" [x] SENT: {body}")

connection.close()
