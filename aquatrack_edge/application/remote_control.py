from dataclasses import dataclass
from datetime import datetime, timedelta
from secrets import randbelow
from typing import Protocol

from aquatrack_edge.config.settings import TelegramSettings, is_placeholder_value
from aquatrack_edge.domain.models import ControlSettings, DashboardSettings
from aquatrack_edge.domain.settings_changes import describe_settings_changes


PIN_TTL = timedelta(minutes=10)
DEFAULT_SUMMARY_LIMIT = 5
MARKDOWN_V2_SPECIAL_CHARS = r"_*[]()~`>#+-=|{}.!"


@dataclass(frozen=True)
class TelegramCommandResult:
    text: str


class RemoteControlRepository(Protocol):
    def get_dashboard_snapshot(self) -> dict:
        ...

    def get_control_settings(self) -> ControlSettings | None:
        ...

    def save_dashboard_settings(self, settings: DashboardSettings) -> None:
        ...

    def append_system_events(self, messages: list[str]) -> None:
        ...

    def get_recent_incidents(self, limit: int = DEFAULT_SUMMARY_LIMIT) -> list[dict]:
        ...

    def get_recent_history(self, limit: int = DEFAULT_SUMMARY_LIMIT) -> list[dict]:
        ...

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

    def close(self) -> None:
        ...


class RemoteControlApplication:
    def __init__(self, repository: RemoteControlRepository, settings: TelegramSettings):
        self.repository = repository
        self.settings = settings

    def handle(self, chat_id: str, text: str) -> TelegramCommandResult:
        command, args = _split_command(text)
        if not command:
            return TelegramCommandResult(f"Send {_code('/help')} for available AquaTrack commands\\.")

        if command == "/help":
            return TelegramCommandResult(_help_text())
        if command == "/pin":
            return TelegramCommandResult(self._verify_pin(chat_id, args))
        if command == "/approve":
            return TelegramCommandResult(self._approve(chat_id, args))

        if not self._is_authorized_admin(chat_id):
            return TelegramCommandResult(
                "\n".join([
                    _heading("Access denied"),
                    "Ask the primary admin to approve your Telegram chat ID\\.",
                    _field("Your chat ID", _code(chat_id)),
                ])
            )

        if command == "/status":
            return TelegramCommandResult(self._status())
        if command == "/settings":
            return TelegramCommandResult(self._settings())
        if command == "/incidents":
            return TelegramCommandResult(self._incidents())
        if command == "/history":
            return TelegramCommandResult(self._history())
        if command == "/manual":
            return TelegramCommandResult(self._update_settings(manual_mode=True))
        if command == "/auto":
            return TelegramCommandResult(self._update_settings(manual_mode=False))
        if command == "/led_on":
            return TelegramCommandResult(self._update_settings(manual_mode=True, manual_led=True))
        if command == "/led_off":
            return TelegramCommandResult(self._update_settings(manual_mode=True, manual_led=False))
        if command == "/buzzer_on":
            return TelegramCommandResult(self._update_settings(manual_mode=True, manual_buzzer=True))
        if command == "/buzzer_off":
            return TelegramCommandResult(self._update_settings(manual_mode=True, manual_buzzer=False))
        if command == "/set_temp":
            return TelegramCommandResult(self._set_temp(args))
        if command == "/set_water":
            return TelegramCommandResult(self._set_water(args))

        return TelegramCommandResult(f"Unknown command\\. Send {_code('/help')} for available AquaTrack commands\\.")

    def close(self) -> None:
        self.repository.close()

    def _approve(self, chat_id: str, args: list[str]) -> str:
        if not self._is_primary_admin(chat_id):
            return f"{_heading('Approval blocked')}\nOnly the primary admin can approve Telegram admins\\."
        if len(args) != 1 or not _valid_chat_id(args[0]):
            return f"{_heading('Usage')}\n{_code('/approve <chat_id>')}"

        target_chat_id = args[0]
        if self._is_primary_admin(target_chat_id) or self.repository.is_telegram_admin(target_chat_id):
            return "\n".join([
                _heading("Already approved"),
                _field("Chat ID", _code(target_chat_id)),
                "This chat already has admin access\\.",
            ])

        pin = str(100000 + randbelow(900000))
        now = datetime.utcnow()
        self.repository.purge_expired_telegram_pins(now)
        self.repository.save_telegram_approval_pin(
            target_chat_id,
            pin,
            chat_id,
            now + PIN_TTL,
        )
        return "\n".join([
            _heading("Approval PIN created"),
            _field("Chat ID", _code(target_chat_id)),
            _field("User command", _code(f"/pin {pin}")),
            _field("Expires", "10 minutes"),
        ])

    def _verify_pin(self, chat_id: str, args: list[str]) -> str:
        if len(args) != 1 or not args[0].isdigit() or len(args[0]) != 6:
            return f"{_heading('Usage')}\n{_code('/pin <6_digit_pin>')}"

        now = datetime.utcnow()
        approved_by = self.repository.consume_telegram_approval_pin(chat_id, args[0], now)
        if not approved_by:
            return "\n".join([
                _heading("PIN rejected"),
                "PIN is invalid, expired, or was created for a different chat ID\\.",
            ])

        self.repository.add_telegram_admin(chat_id, approved_by)
        return f"{_heading('Access approved')}\nSend {_code('/help')} for AquaTrack commands\\."

    def _status(self) -> str:
        snapshot = self.repository.get_dashboard_snapshot()
        live = snapshot.get("live") or {}
        settings = snapshot.get("settings") or {}
        if not live:
            return f"{_heading('AquaTrack status')}\nNo telemetry has been recorded yet\\."

        temp = _number(live.get("temperature"))
        humidity = _number(live.get("humidity"))
        water = live.get("water_level", "unknown")
        dht_ok = bool(settings.get("dht_status"))
        water_ok = bool(settings.get("water_status"))
        temp_min = _number(settings.get("temp_min"))
        temp_max = _number(settings.get("temp_max"))
        threshold = settings.get("water_threshold", "unknown")
        manual = bool(settings.get("manual_mode"))
        temp_alert = not dht_ok or _outside_range(live.get("temperature"), settings.get("temp_min"), settings.get("temp_max"))
        water_alert = not water_ok or _below(live.get("water_level"), settings.get("water_threshold"))

        return "\n".join([
            _heading("AquaTrack status"),
            _field("Temperature", f"{temp} C ({temp_min}-{temp_max} C)"),
            _field("Humidity", f"{humidity}%"),
            _field("Water level", f"{water} (threshold {threshold})"),
            _field("Mode", "MANUAL" if manual else "AUTOMATIC"),
            _field("DHT", "OK" if dht_ok else "FAULT"),
            _field("Water sensor", "OK" if water_ok else "FAULT"),
            _field("Alerts", "ACTIVE" if temp_alert or water_alert else "clear"),
        ])

    def _settings(self) -> str:
        settings = self._current_dashboard_settings()
        return "\n".join([
            _heading("AquaTrack settings"),
            _field("Temperature range", f"{settings.temp_min:g}-{settings.temp_max:g} C"),
            _field("Chart range", f"{settings.chart_min:g}-{settings.chart_max:g} C"),
            _field("Water threshold", settings.water_threshold),
            _field("Mode", "MANUAL" if settings.manual_mode else "AUTOMATIC"),
            _field("Manual LED", "ON" if settings.manual_led else "OFF"),
            _field("Manual buzzer", "ON" if settings.manual_buzzer else "OFF"),
            _field("DHT status", "OK" if settings.dht_status else "FAULT"),
            _field("Water status", "OK" if settings.water_status else "FAULT"),
        ])

    def _incidents(self) -> str:
        incidents = self.repository.get_recent_incidents(DEFAULT_SUMMARY_LIMIT)
        if not incidents:
            return f"{_heading('Latest incidents')}\nNo incident logs found\\."
        lines = [_heading("Latest incidents")]
        for incident in incidents:
            lines.append(
                f"{_code(incident['timestamp'])} "
                f"{_bold(str(incident['severity']).upper())} "
                f"{_italic(incident['type'])}: {_escape(incident['message'])}"
            )
        return "\n".join(lines)

    def _history(self) -> str:
        history = self.repository.get_recent_history(DEFAULT_SUMMARY_LIMIT)
        if not history:
            return f"{_heading('Latest telemetry')}\nNo telemetry history found\\."
        lines = [_heading("Latest telemetry")]
        for sample in history:
            lines.append(
                f"{_code(sample['timestamp'])} "
                f"{_escape(sample['temperature'])} C, "
                f"{_escape(sample['humidity'])}%, water {_escape(sample['water_level'])}"
            )
        return "\n".join(lines)

    def _set_temp(self, args: list[str]) -> str:
        if len(args) != 2:
            return f"{_heading('Usage')}\n{_code('/set_temp <min> <max>')}"
        try:
            temp_min = float(args[0])
            temp_max = float(args[1])
        except ValueError:
            return f"{_heading('Invalid temperature')}\nTemperature values must be numbers\\."
        if temp_min >= temp_max:
            return f"{_heading('Invalid temperature')}\nTemperature minimum must be lower than maximum\\."
        return self._update_settings(temp_min=temp_min, temp_max=temp_max)

    def _set_water(self, args: list[str]) -> str:
        if len(args) != 1:
            return f"{_heading('Usage')}\n{_code('/set_water <threshold>')}"
        try:
            threshold = int(args[0])
        except ValueError:
            return f"{_heading('Invalid water threshold')}\nWater threshold must be an integer\\."
        if threshold < 0 or threshold > 1023:
            return f"{_heading('Invalid water threshold')}\nWater threshold must be between 0 and 1023\\."
        return self._update_settings(water_threshold=threshold)

    def _update_settings(self, **changes) -> str:
        previous = self.repository.get_control_settings()
        settings = self._current_dashboard_settings()
        next_settings = DashboardSettings(
            temp_min=changes.get("temp_min", settings.temp_min),
            temp_max=changes.get("temp_max", settings.temp_max),
            chart_min=settings.chart_min,
            chart_max=settings.chart_max,
            water_threshold=changes.get("water_threshold", settings.water_threshold),
            manual_mode=changes.get("manual_mode", settings.manual_mode),
            manual_led=changes.get("manual_led", settings.manual_led),
            manual_buzzer=changes.get("manual_buzzer", settings.manual_buzzer),
            dht_status=settings.dht_status,
            water_status=settings.water_status,
        )
        self.repository.save_dashboard_settings(next_settings)
        messages = describe_settings_changes(previous, next_settings)
        self.repository.append_system_events(messages)
        state = (
            "\n".join([
                _field("Mode", "MANUAL" if next_settings.manual_mode else "AUTOMATIC"),
                _field("LED", "ON" if next_settings.manual_led else "OFF"),
                _field("Buzzer", "ON" if next_settings.manual_buzzer else "OFF"),
                _field("Temperature range", f"{next_settings.temp_min:g}-{next_settings.temp_max:g} C"),
                _field("Water threshold", next_settings.water_threshold),
            ])
        )
        if not messages:
            return f"{_heading('No settings changed')}\n{state}"
        return f"{_heading('Settings updated')}\n{state}"

    def _current_dashboard_settings(self) -> DashboardSettings:
        snapshot = self.repository.get_dashboard_snapshot()
        settings = snapshot.get("settings")
        if not settings:
            raise RuntimeError("System settings are not available.")
        return DashboardSettings(
            temp_min=float(settings["temp_min"]),
            temp_max=float(settings["temp_max"]),
            chart_min=float(settings["chart_min"]),
            chart_max=float(settings["chart_max"]),
            water_threshold=int(settings["water_threshold"]),
            manual_mode=bool(settings["manual_mode"]),
            manual_led=bool(settings["manual_led"]),
            manual_buzzer=bool(settings["manual_buzzer"]),
            dht_status=bool(settings["dht_status"]),
            water_status=bool(settings["water_status"]),
        )

    def _is_authorized_admin(self, chat_id: str) -> bool:
        return self._is_primary_admin(chat_id) or self.repository.is_telegram_admin(chat_id)

    def _is_primary_admin(self, chat_id: str) -> bool:
        primary = self.settings.primary_admin_chat_id
        return not is_placeholder_value(primary) and chat_id == primary


def _split_command(text: str) -> tuple[str, list[str]]:
    parts = text.strip().split()
    if not parts:
        return "", []
    command = parts[0].split("@", 1)[0].lower()
    return command, parts[1:]


def _valid_chat_id(value: str) -> bool:
    return value.lstrip("-").isdigit()


def _help_text() -> str:
    return "\n".join([
        _heading("AquaTrack commands"),
        _command_help("/status", "live telemetry and alerts"),
        _command_help("/settings", "current thresholds and mode"),
        _command_help("/incidents", "latest incident log"),
        _command_help("/history", "latest telemetry samples"),
        _command_help("/manual", "enable manual override"),
        _command_help("/auto", "return to automatic mode"),
        _command_help("/led_on", "turn manual LED control on"),
        _command_help("/led_off", "turn manual LED control off"),
        _command_help("/buzzer_on", "turn manual buzzer control on"),
        _command_help("/buzzer_off", "turn manual buzzer control off"),
        _command_help("/set_temp <min> <max>", "update safe temperature range"),
        _command_help("/set_water <threshold>", "update water threshold"),
        _command_help("/pin <6 digit pin>", "finish admin approval"),
        _command_help("/approve <chat id>", "primary admin only"),
    ])


def _heading(value: str) -> str:
    return _bold(value)


def _command_help(command: str, description: str) -> str:
    return f"{_code(command)} \\- {_escape(description)}"


def _field(label: str, value) -> str:
    value_text = value if isinstance(value, _DecoratedText) else _escape(value)
    return f"{_bold(label)}: {value_text}"


def _bold(value) -> str:
    return f"*{_escape(value)}*"


def _italic(value) -> str:
    return f"_{_escape(value)}_"


def _code(value) -> "_DecoratedText":
    text = str(value).replace("\\", "\\\\").replace("`", "\\`")
    return _DecoratedText(f"`{text}`")


def _escape(value) -> str:
    text = str(value)
    escaped = []
    for character in text:
        if character == "\\":
            escaped.append("\\\\")
        elif character in MARKDOWN_V2_SPECIAL_CHARS:
            escaped.append(f"\\{character}")
        else:
            escaped.append(character)
    return "".join(escaped)


class _DecoratedText(str):
    pass


def _number(value) -> str:
    if value is None:
        return "unknown"
    try:
        return f"{float(value):g}"
    except (TypeError, ValueError):
        return str(value)


def _outside_range(value, lower, upper) -> bool:
    try:
        return float(value) < float(lower) or float(value) > float(upper)
    except (TypeError, ValueError):
        return True


def _below(value, threshold) -> bool:
    try:
        return int(value) < int(threshold)
    except (TypeError, ValueError):
        return True
