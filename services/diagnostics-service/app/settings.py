from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация сервиса. Значения берутся из переменных окружения или файла .env."""

    database_url: str = "sqlite:///./service.db"
    amqp_url: str = "amqp://guest:guest@localhost:5672/"
    exchange_name: str = "hospital.events"
    enable_consumer: bool = True
    service_name: str = "unknown"  # имя сервиса для метрик и логов (SERVICE_NAME)

    # Адреса других микросервисов (для синхронных REST-вызовов)
    verification_url: str = "http://localhost:8001"
    doctor_url: str = "http://localhost:8002"
    booking_url: str = "http://localhost:8003"
    consultation_url: str = "http://localhost:8004"
    diagnostics_url: str = "http://localhost:8005"
    treatment_url: str = "http://localhost:8006"
    hospitalization_url: str = "http://localhost:8007"
    payment_url: str = "http://localhost:8008"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
