import os
import sys
from datetime import datetime
from time import sleep

import pika

HOST = os.getenv("RABBIT_HOST", "localhost")
USER, PASSWORD = os.getenv("RABBIT_USER", "guest"), os.getenv("RABBIT_PASS", "guest")
EXCHANGE = "ikbo-66-23_lobachev_direct"

if len(sys.argv) > 1 and sys.argv[1] == "errors":
    QUEUE, BINDINGS = "ikbo-66-23_lobachev_errors", ["payment.error"]
else:
    QUEUE, BINDINGS = "ikbo-66-23_lobachev", ["payment.success", "payment.error"]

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
    try:
        delay = int(body.decode())  # задержка = число из тела сообщения
    except ValueError:
        delay = 0
        print(f" [!] В теле не число: {body!r}, задержка 0 с")
    print(f"{datetime.now():%H:%M:%S} [x] {QUEUE} Received {method.routing_key!r}: "
          f"{body.decode()} -> обработка {delay} с")
    sleep(delay)
    ch.basic_ack(delivery_tag=method.delivery_tag)
    print(f"{datetime.now():%H:%M:%S} [x] Done")


channel.basic_consume(queue=QUEUE, on_message_callback=callback)
print(f" [*] Очередь {QUEUE} (durable), привязки: {BINDINGS}. Выход – CTRL+C")
try:
    channel.start_consuming()
except KeyboardInterrupt:
    connection.close()
