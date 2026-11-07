import os

# Тесты никогда не трогают «боевую» БД и брокер:
# компонентные тесты работают с отдельной SQLite-базой, consumer RabbitMQ отключён.
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["ENABLE_CONSUMER"] = "false"
if os.path.exists("test.db"):
    os.remove("test.db")

import pytest  # noqa: E402


class FakePublisher:
    """Мок брокера: запоминает опубликованные события вместо отправки в RabbitMQ."""

    def __init__(self) -> None:
        self.events: list[tuple[str, dict]] = []

    def publish(self, routing_key: str, payload: dict) -> None:
        self.events.append((routing_key, payload))


@pytest.fixture()
def publisher() -> FakePublisher:
    return FakePublisher()
