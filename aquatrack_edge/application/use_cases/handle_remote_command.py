from datetime import UTC, datetime, timedelta
from secrets import randbelow

from aquatrack_edge.application.dto.dashboard import DashboardSnapshot
from aquatrack_edge.application.dto.remote_command import (
    RemoteCommandResult,
    code_field,
    command_help,
    field,
    history_line,
    incident_line,
    text,
)
from aquatrack_edge.application.ports.dashboard import DashboardSnapshotReader
from aquatrack_edge.application.ports.incidents import IncidentRepository
from aquatrack_edge.application.ports.settings import ControlSettingsStore
from aquatrack_edge.application.ports.telegram_access import RemoteAccessStore
from aquatrack_edge.application.ports.telemetry import TelemetryRepository
from aquatrack_edge.domain.models import DashboardSettings
from aquatrack_edge.domain.settings_changes import describe_settings_changes


PIN_TTL = timedelta(minutes=10)
DEFAULT_SUMMARY_LIMIT = 5


class HandleRemoteCommand:
    def __init__(
        self,
        dashboard_reader: DashboardSnapshotReader,
        settings_store: ControlSettingsStore,
        incident_repository: IncidentRepository,
        telemetry_repository: TelemetryRepository,
        remote_access_store: RemoteAccessStore,
        primary_admin_chat_id: str,
    ):
        self.dashboard_reader = dashboard_reader
        self.settings_store = settings_store
        self.incident_repository = incident_repository
        self.telemetry_repository = telemetry_repository
        self.remote_access_store = remote_access_store
        self.primary_admin_chat_id = primary_admin_chat_id

    def handle(self, chat_id: str, message: str) -> RemoteCommandResult:
        command, args = _split_command(message)
        if not command:
            return RemoteCommandResult("AquaTrack", (text("Send /help for available AquaTrack commands."),))

        if command == "/help":
            return _help_result()
        if command == "/pin":
            return self._verify_pin(chat_id, args)
        if command == "/approve":
            return self._approve(chat_id, args)

        if not self._is_authorized_admin(chat_id):
            return RemoteCommandResult(
                "Access denied",
                (
                    text("Ask the primary admin to approve your Telegram chat ID."),
                    code_field("Your chat ID", chat_id),
                ),
            )

        if command == "/status":
            return self._status()
        if command == "/settings":
            return self._settings()
        if command == "/incidents":
            return self._incidents()
        if command == "/history":
            return self._history()
        if command == "/manual":
            return self._update_settings(manual_mode=True)
        if command == "/auto":
            return self._update_settings(manual_mode=False)
        if command == "/led_on":
            return self._update_settings(manual_mode=True, manual_led=True)
        if command == "/led_off":
            return self._update_settings(manual_mode=True, manual_led=False)
        if command == "/buzzer_on":
            return self._update_settings(manual_mode=True, manual_buzzer=True)
        if command == "/buzzer_off":
            return self._update_settings(manual_mode=True, manual_buzzer=False)
        if command == "/set_temp":
            return self._set_temp(args)
        if command == "/set_water":
            return self._set_water(args)

        return RemoteCommandResult("Unknown command", (text("Send /help for available AquaTrack commands."),))

    def handle_authorized(self, message: str) -> RemoteCommandResult:
        command, args = _split_command(message)
        if command == "/status":
            return self._status()
        if command == "/settings":
            return self._settings()
        if command == "/incidents":
            return self._incidents()
        if command == "/history":
            return self._history()
        if command == "/manual":
            return self._update_settings(manual_mode=True)
        if command == "/auto":
            return self._update_settings(manual_mode=False)
        if command == "/led_on":
            return self._update_settings(manual_mode=True, manual_led=True)
        if command == "/led_off":
            return self._update_settings(manual_mode=True, manual_led=False)
        if command == "/buzzer_on":
            return self._update_settings(manual_mode=True, manual_buzzer=True)
        if command == "/buzzer_off":
            return self._update_settings(manual_mode=True, manual_buzzer=False)
        if command == "/set_temp":
            return self._set_temp(args)
        if command == "/set_water":
            return self._set_water(args)
        return RemoteCommandResult("Unknown command", (text("Send /help for available AquaTrack commands."),))

    def _approve(self, chat_id: str, args: list[str]) -> RemoteCommandResult:
        if not self._is_primary_admin(chat_id):
            return RemoteCommandResult("Approval blocked", (text("Only the primary admin can approve Telegram admins."),))
        if len(args) != 1 or not _valid_chat_id(args[0]):
            return RemoteCommandResult("Usage", (text("/approve <chat_id>"),))

        target_chat_id = args[0]
        if self._is_primary_admin(target_chat_id) or self.remote_access_store.is_telegram_admin(target_chat_id):
            return RemoteCommandResult(
                "Already approved",
                (
                    code_field("Chat ID", target_chat_id),
                    text("This chat already has admin access."),
                ),
            )

        pin = str(100000 + randbelow(900000))
        now = datetime.now(UTC).replace(tzinfo=None)
        self.remote_access_store.purge_expired_telegram_pins(now)
        self.remote_access_store.save_telegram_approval_pin(
            target_chat_id,
            pin,
            chat_id,
            now + PIN_TTL,
        )
        return RemoteCommandResult(
            "Approval PIN created",
            (
                code_field("Chat ID", target_chat_id),
                code_field("User command", f"/pin {pin}"),
                field("Expires", "10 minutes"),
            ),
        )

    def _verify_pin(self, chat_id: str, args: list[str]) -> RemoteCommandResult:
        if len(args) != 1 or not args[0].isdigit() or len(args[0]) != 6:
            return RemoteCommandResult("Usage", (text("/pin <6_digit_pin>"),))

        now = datetime.now(UTC).replace(tzinfo=None)
        approved_by = self.remote_access_store.consume_telegram_approval_pin(chat_id, args[0], now)
        if not approved_by:
            return RemoteCommandResult(
                "PIN rejected",
                (text("PIN is invalid, expired, or was created for a different chat ID."),),
            )

        self.remote_access_store.add_telegram_admin(chat_id, approved_by)
        return RemoteCommandResult("Access approved", (text("Send /help for AquaTrack commands."),))

    def _status(self) -> RemoteCommandResult:
        snapshot = self.dashboard_reader.get_dashboard_snapshot()
        live = snapshot.live
        settings = snapshot.settings
        if not live:
            return RemoteCommandResult("AquaTrack status", (text("No telemetry has been recorded yet."),))

        temp = _number(live.temperature)
        humidity = _number(live.humidity)
        water = live.water_level if live.water_level is not None else "unknown"
        dht_ok = bool(settings.dht_status) if settings else False
        water_ok = bool(settings.water_status) if settings else False
        temp_min = _number(settings.temp_min if settings else None)
        temp_max = _number(settings.temp_max if settings else None)
        threshold = settings.water_threshold if settings else "unknown"
        manual = bool(settings.manual_mode) if settings else False
        temp_alert = not dht_ok or _outside_range(
            live.temperature,
            settings.temp_min if settings else None,
            settings.temp_max if settings else None,
        )
        water_alert = not water_ok or _below(live.water_level, settings.water_threshold if settings else None)

        return RemoteCommandResult(
            "AquaTrack status",
            (
                field("Temperature", f"{temp} C ({temp_min}-{temp_max} C)"),
                field("Humidity", f"{humidity}%"),
                field("Water level", f"{water} (threshold {threshold})"),
                field("Mode", "MANUAL" if manual else "AUTOMATIC"),
                field("DHT", "OK" if dht_ok else "FAULT"),
                field("Water sensor", "OK" if water_ok else "FAULT"),
                field("Alerts", "ACTIVE" if temp_alert or water_alert else "clear"),
            ),
        )

    def _settings(self) -> RemoteCommandResult:
        settings = self._current_dashboard_settings()
        return RemoteCommandResult(
            "AquaTrack settings",
            (
                field("Temperature range", f"{settings.temp_min:g}-{settings.temp_max:g} C"),
                field("Chart range", f"{settings.chart_min:g}-{settings.chart_max:g} C"),
                field("Water threshold", settings.water_threshold),
                field("Mode", "MANUAL" if settings.manual_mode else "AUTOMATIC"),
                field("Manual LED", "ON" if settings.manual_led else "OFF"),
                field("Manual buzzer", "ON" if settings.manual_buzzer else "OFF"),
                field("DHT status", "OK" if settings.dht_status else "FAULT"),
                field("Water status", "OK" if settings.water_status else "FAULT"),
            ),
        )

    def _incidents(self) -> RemoteCommandResult:
        incidents = self.incident_repository.get_recent_incidents(DEFAULT_SUMMARY_LIMIT)
        if not incidents:
            return RemoteCommandResult("Latest incidents", (text("No incident logs found."),))
        return RemoteCommandResult(
            "Latest incidents",
            tuple(
                incident_line(
                    incident["timestamp"],
                    str(incident["severity"]).upper(),
                    incident["type"],
                    incident["message"],
                )
                for incident in incidents
            ),
        )

    def _history(self) -> RemoteCommandResult:
        history = self.telemetry_repository.get_recent_history(DEFAULT_SUMMARY_LIMIT)
        if not history:
            return RemoteCommandResult("Latest telemetry", (text("No telemetry history found."),))
        return RemoteCommandResult(
            "Latest telemetry",
            tuple(
                history_line(sample["timestamp"], sample["temperature"], sample["humidity"], sample["water_level"])
                for sample in history
            ),
        )

    def _set_temp(self, args: list[str]) -> RemoteCommandResult:
        if len(args) != 2:
            return RemoteCommandResult("Usage", (text("/set_temp <min> <max>"),))
        try:
            temp_min = float(args[0])
            temp_max = float(args[1])
        except ValueError:
            return RemoteCommandResult("Invalid temperature", (text("Temperature values must be numbers."),))
        if temp_min >= temp_max:
            return RemoteCommandResult("Invalid temperature", (text("Temperature minimum must be lower than maximum."),))
        return self._update_settings(temp_min=temp_min, temp_max=temp_max)

    def _set_water(self, args: list[str]) -> RemoteCommandResult:
        if len(args) != 1:
            return RemoteCommandResult("Usage", (text("/set_water <threshold>"),))
        try:
            threshold = int(args[0])
        except ValueError:
            return RemoteCommandResult("Invalid water threshold", (text("Water threshold must be an integer."),))
        if threshold < 0 or threshold > 1023:
            return RemoteCommandResult("Invalid water threshold", (text("Water threshold must be between 0 and 1023."),))
        return self._update_settings(water_threshold=threshold)

    def _update_settings(self, **changes) -> RemoteCommandResult:
        previous = self.settings_store.get_control_settings()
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
        self.settings_store.save_dashboard_settings(next_settings)
        messages = describe_settings_changes(previous, next_settings)
        self.incident_repository.append_system_events(messages)
        lines = (
            field("Mode", "MANUAL" if next_settings.manual_mode else "AUTOMATIC"),
            field("LED", "ON" if next_settings.manual_led else "OFF"),
            field("Buzzer", "ON" if next_settings.manual_buzzer else "OFF"),
            field("Temperature range", f"{next_settings.temp_min:g}-{next_settings.temp_max:g} C"),
            field("Water threshold", next_settings.water_threshold),
        )
        if not messages:
            return RemoteCommandResult("No settings changed", lines)
        return RemoteCommandResult("Settings updated", lines)

    def _current_dashboard_settings(self) -> DashboardSettings:
        snapshot: DashboardSnapshot = self.dashboard_reader.get_dashboard_snapshot()
        settings = snapshot.settings
        if not settings:
            raise RuntimeError("System settings are not available.")
        return DashboardSettings(
            temp_min=settings.temp_min,
            temp_max=settings.temp_max,
            chart_min=settings.chart_min,
            chart_max=settings.chart_max,
            water_threshold=settings.water_threshold,
            manual_mode=settings.manual_mode,
            manual_led=settings.manual_led,
            manual_buzzer=settings.manual_buzzer,
            dht_status=settings.dht_status,
            water_status=settings.water_status,
        )

    def _is_authorized_admin(self, chat_id: str) -> bool:
        return self._is_primary_admin(chat_id) or self.remote_access_store.is_telegram_admin(chat_id)

    def _is_primary_admin(self, chat_id: str) -> bool:
        return bool(self.primary_admin_chat_id) and chat_id == self.primary_admin_chat_id


def _split_command(value: str) -> tuple[str, list[str]]:
    parts = value.strip().split()
    if not parts:
        return "", []
    command = parts[0].split("@", 1)[0].lower()
    return command, parts[1:]


def _valid_chat_id(value: str) -> bool:
    return value.lstrip("-").isdigit()


def _help_result() -> RemoteCommandResult:
    return RemoteCommandResult(
        "AquaTrack commands",
        (
            command_help("/status", "live telemetry and alerts"),
            command_help("/settings", "current thresholds and mode"),
            command_help("/incidents", "latest incident log"),
            command_help("/history", "latest telemetry samples"),
            command_help("/manual", "enable manual override"),
            command_help("/auto", "return to automatic mode"),
            command_help("/led_on", "turn manual LED control on"),
            command_help("/led_off", "turn manual LED control off"),
            command_help("/buzzer_on", "turn manual buzzer control on"),
            command_help("/buzzer_off", "turn manual buzzer control off"),
            command_help("/set_temp <min> <max>", "update safe temperature range"),
            command_help("/set_water <threshold>", "update water threshold"),
            command_help("/pin <6 digit pin>", "finish admin approval"),
            command_help("/approve <chat id>", "primary admin only"),
        ),
    )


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
