import asyncio
import json
import logging
from typing import Callable

import pika
from aio_pika import ExchangeType, IncomingMessage, connect_robust

from app.metrics import EVENTS_CONSUMED, EVENTS_PUBLISHED
from app.settings import settings

log = logging.getLogger(__name__)


class EventPublisher:
    """Публикует интеграционные события в topic-обменник hospital.events."""

    def publish(self, routing_key: str, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=str).encode()
        try:
            connection = pika.BlockingConnection(pika.URLParameters(settings.amqp_url))
            channel = connection.channel()
            channel.exchange_declare(exchange=settings.exchange_name,
                                     exchange_type="topic", durable=True)
            channel.basic_publish(
                exchange=settings.exchange_name,
                routing_key=routing_key,
                body=body,
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=pika.DeliveryMode.Persistent),
            )
            connection.close()
            log.info("Опубликовано событие %s: %s", routing_key, payload)
            EVENTS_PUBLISHED.labels(settings.service_name, routing_key).inc()
        except Exception as exc:
            log.error("Не удалось опубликовать %s: %s", routing_key, exc)


def get_publisher() -> EventPublisher:
    return EventPublisher()


async def start_consumer(queue_name: str, handlers: dict[str, Callable[[dict], None]]):
    """Подписывает устойчивую очередь на нужные ключи и вызывает обработчики.

    handlers: {routing_key: функция(data)}
    """
    while True:  # брокер может стартовать позже сервиса
        try:
            connection = await connect_robust(settings.amqp_url)
            break
        except Exception as exc:
            log.warning("RabbitMQ недоступен, повтор через 5 с: %s", exc)
            await asyncio.sleep(5)

    channel = await connection.channel()
    await channel.set_qos(prefetch_count=10)
    exchange = await channel.declare_exchange(settings.exchange_name, ExchangeType.TOPIC,
                                              durable=True)
    queue = await channel.declare_queue(queue_name, durable=True)
    for routing_key in handlers:
        await queue.bind(exchange, routing_key=routing_key)

    async def on_message(msg: IncomingMessage):
        try:
            data = json.loads(msg.body.decode())
            log.info("Получено событие %s: %s", msg.routing_key, data)
            await asyncio.to_thread(handlers[msg.routing_key], data)
            EVENTS_CONSUMED.labels(settings.service_name, msg.routing_key).inc()
            await msg.ack()
        except Exception:
            log.exception("Ошибка обработки сообщения %s", msg.routing_key)
            await msg.nack(requeue=False)  # «ядовитое» сообщение не зацикливаем

    await queue.consume(on_message)
    log.info("Слушаю очередь %s (ключи: %s)", queue_name, ", ".join(handlers))
    return connection
