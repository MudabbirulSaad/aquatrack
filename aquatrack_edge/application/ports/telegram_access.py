from datetime import datetime
from typing import Protocol


class RemoteAccessStore(Protocol):
    def is_telegram_admin(self, chat_id: str) -> bool:
        ...

    def add_telegram_admin(self, chat_id: str, approved_by: str) -> None:
        ...

    def save_telegram_approval_pin(self, chat_id: str, pin: str, created_by: str, expires_at: datetime) -> None:
        ...

    def consume_telegram_approval_pin(self, chat_id: str, pin: str, now: datetime) -> str | None:
        ...

    def purge_expired_telegram_pins(self, now: datetime) -> None:
        ...
