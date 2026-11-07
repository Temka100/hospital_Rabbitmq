import os
from datetime import datetime
from time import sleep

import pika

HOST = os.getenv("RABBIT_HOST", "localhost")
USER, PASSWORD = os.getenv("RABBIT_USER", "guest"), os.getenv("RABBIT_PASS", "guest")
EXCHANGE = "ikbo-66-23_panin_direct"
QUEUE = "ikbo-66-23_panin"
BINDINGS = ["appointment.created", "appointment.cancelled"]

connection = pika.BlockingConnection(pika.ConnectionParameters(
    HOST, 5672, credentials=pika.PlainCredentials(USER, PASSWORD)))
channel = connection.channel()
channel.exchange_declare(exchange=EXCHANGE, exchange_type="direct", durable=True)

# устойчивая очередь: сохраняется при перезапуске брокера
channel.queue_declare(queue=QUEUE, durable=True)
for key in BINDINGS:
    channel.queue_bind(exchange=EXCHANGE, queue=QUEUE, routing_key=key)

channel.basic_qos(prefetch_count=1)


def callback(ch, method, properties, body):
    text = body.decode()
    delay = len(text)  # задержка = длина тела сообщения (в символах)
    print(f"{datetime.now():%H:%M:%S} [x] Received {method.routing_key!r}: {text} "
          f"-> обработка {delay} с")
    sleep(delay)
    ch.basic_ack(delivery_tag=method.delivery_tag)
    print(f"{datetime.now():%H:%M:%S} [x] Done")


channel.basic_consume(queue=QUEUE, on_message_callback=callback)
print(f" [*] Очередь {QUEUE} (durable), привязки: {BINDINGS}. Выход – CTRL+C")
try:
    channel.start_consuming()
except KeyboardInterrupt:
    connection.close()
