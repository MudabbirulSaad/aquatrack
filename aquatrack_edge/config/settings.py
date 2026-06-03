import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"
PLACEHOLDER_PREFIX = "replace_with_"


def load_environment() -> None:
    load_dotenv(dotenv_path=ENV_PATH)


def is_placeholder_value(value: str) -> bool:
    return not value or value.startswith(PLACEHOLDER_PREFIX)


def _bool_env(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


def _int_env(name: str, default: str) -> int:
    return int(os.getenv(name, default))


def _float_env(name: str, default: str) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return float(default)


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    user: str
    password: str
    database: str
    autocommit: bool = True

    def connect_kwargs(self, include_database: bool = True) -> dict:
        kwargs = {
            "host": self.host,
            "user": self.user,
            "password": self.password,
            "autocommit": self.autocommit,
        }
        if include_database:
            kwargs["database"] = self.database
        return kwargs


@dataclass(frozen=True)
class SerialSettings:
    port: str
    baud_rate: int


@dataclass(frozen=True)
class MqttSettings:
    enabled: bool
    host: str
    port: int
    client_id: str
    topic_prefix: str


@dataclass(frozen=True)
class TelegramSettings:
    enabled: bool
    bot_token: str
    primary_admin_chat_id: str
    timeout: float


@dataclass(frozen=True)
class ThingSpeakSettings:
    enabled: bool
    channel_id: str
    write_api_key: str
    upload_interval: float


@dataclass(frozen=True)
class HttpSettings:
    host: str
    port: int


@dataclass(frozen=True)
class AiSettings:
    enabled: bool
    groq_api_key: str
    groq_model: str
    timeout: float
    reasoning_effort: str
    confirmation_ttl_seconds: int


@dataclass(frozen=True)
class Settings:
    database: DatabaseSettings
    serial: SerialSettings
    mqtt: MqttSettings
    telegram: TelegramSettings
    thingspeak: ThingSpeakSettings
    http: HttpSettings
    ai: AiSettings


def load_settings() -> Settings:
    load_environment()
    return Settings(
        database=DatabaseSettings(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            user=os.getenv("DB_USER", "tutoruser"),
            password=os.getenv("DB_PASS", "tutorpassword"),
            database=os.getenv("DB_NAME", "aqua_db"),
        ),
        serial=SerialSettings(
            port=os.getenv("SERIAL_PORT", "/dev/ttyACM0"),
            baud_rate=_int_env("BAUD_RATE", "9600"),
        ),
        mqtt=MqttSettings(
            enabled=_bool_env("MQTT_ENABLED", "true"),
            host=os.getenv("MQTT_HOST", "127.0.0.1"),
            port=_int_env("MQTT_PORT", "1883"),
            client_id=os.getenv("MQTT_CLIENT_ID", "aquatrack-edge"),
            topic_prefix=os.getenv("MQTT_TOPIC_PREFIX", "aquatrack").strip("/"),
        ),
        telegram=TelegramSettings(
            enabled=_bool_env("TELEGRAM_ENABLED"),
            bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
            primary_admin_chat_id=os.getenv("TELEGRAM_PRIMARY_ADMIN_CHAT_ID", "").strip(),
            timeout=_float_env("TELEGRAM_TIMEOUT", "20"),
        ),
        thingspeak=ThingSpeakSettings(
            enabled=_bool_env("THINGSPEAK_ENABLED"),
            channel_id=os.getenv("THINGSPEAK_CHANNEL_ID", "").strip(),
            write_api_key=os.getenv("THINGSPEAK_WRITE_API_KEY", "").strip(),
            upload_interval=max(_float_env("THINGSPEAK_UPLOAD_INTERVAL", "20"), 15.0),
        ),
        http=HttpSettings(
            host=os.getenv("EDGE_API_HOST", "0.0.0.0"),
            port=_int_env("EDGE_API_PORT", "8000"),
        ),
        ai=AiSettings(
            enabled=_bool_env("AI_ASSISTANT_ENABLED"),
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip(),
            timeout=_float_env("GROQ_TIMEOUT", "20"),
            reasoning_effort=os.getenv("GROQ_REASONING_EFFORT", "low").strip().lower(),
            confirmation_ttl_seconds=_int_env("AI_CONFIRMATION_TTL_SECONDS", "120"),
        ),
    )
