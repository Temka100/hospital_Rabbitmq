import os
import random
import sys
from datetime import datetime
from time import sleep

import pika

HOST = os.getenv("RABBIT_HOST", "localhost")
USER, PASSWORD = os.getenv("RABBIT_USER", "guest"), os.getenv("RABBIT_PASS", "guest")
EXCHANGE = "ikbo-66-23_silyutin_fanout"
QUEUE = sys.argv[1] if len(sys.argv) > 1 else "ikbo-66-23_silyutin"

connection = pika.BlockingConnection(pika.ConnectionParameters(
    HOST, 5672, credentials=pika.PlainCredentials(USER, PASSWORD)))
channel = connection.channel()
channel.exchange_declare(exchange=EXCHANGE, exchange_type="fanout")

# авто-удаляемая очередь: удаляется, когда от неё отключатся все потребители
channel.queue_declare(queue=QUEUE, auto_delete=True)
channel.queue_bind(exchange=EXCHANGE, queue=QUEUE)  # для fanout ключ не нужен

channel.basic_qos(prefetch_count=1)


def callback(ch, method, properties, body):
    delay = random.randint(1, 5)  # задержка – случайное число секунд от 1 до 5
    print(f"{datetime.now():%H:%M:%S} [x] {QUEUE} Received: {body.decode()} "
          f"-> обработка {delay} с")
    sleep(delay)
    ch.basic_ack(delivery_tag=method.delivery_tag)
    print(f"{datetime.now():%H:%M:%S} [x] Done")


channel.basic_consume(queue=QUEUE, on_message_callback=callback)
print(f" [*] Очередь {QUEUE} (auto-delete) привязана к {EXCHANGE}. Выход – CTRL+C")
try:
    channel.start_consuming()
except KeyboardInterrupt:
    connection.close()
