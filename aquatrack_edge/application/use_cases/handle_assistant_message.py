from datetime import UTC, datetime, timedelta
from collections.abc import Iterator
from secrets import token_urlsafe

from aquatrack_edge.application.dto.assistant import (
    AssistantContext,
    AssistantModelReply,
    AssistantResponse,
    AssistantStreamEvent,
    AssistantTurn,
)
from aquatrack_edge.application.dto.remote_command import RemoteCommandResult
from aquatrack_edge.application.ports.ai_assistant import AiAssistant
from aquatrack_edge.application.ports.dashboard import DashboardSnapshotReader
from aquatrack_edge.application.ports.telegram_access import RemoteAccessStore
from aquatrack_edge.application.use_cases.handle_remote_command import HandleRemoteCommand


READ_ONLY_COMMANDS = {"/status", "/settings", "/incidents", "/history"}
CONTROL_COMMANDS = {
    "/manual",
    "/auto",
    "/led_on",
    "/led_off",
    "/buzzer_on",
    "/buzzer_off",
    "/set_temp",
    "/set_water",
}
ALLOWED_COMMANDS = READ_ONLY_COMMANDS | CONTROL_COMMANDS


class HandleAssistantMessage:
    def __init__(
        self,
        assistant: AiAssistant,
        dashboard_reader: DashboardSnapshotReader,
        remote_control: HandleRemoteCommand,
        remote_access_store: RemoteAccessStore,
        primary_admin_chat_id: str,
        confirmation_ttl_seconds: int,
    ):
        self.assistant = assistant
        self.dashboard_reader = dashboard_reader
        self.remote_control = remote_control
        self.remote_access_store = remote_access_store
        self.primary_admin_chat_id = primary_admin_chat_id
        self.confirmation_ttl = timedelta(seconds=max(confirmation_ttl_seconds, 1))
        self.pending_confirmations: dict[str, _PendingConfirmation] = {}

    def handle_dashboard_message(self, message: str, history: tuple[AssistantTurn, ...] = ()) -> AssistantResponse:
        return self._handle_message(
            surface="dashboard",
            actor_id="dashboard",
            message=message,
            history=history,
            authorized=True,
        )

    def stream_dashboard_message(
        self,
        message: str,
        history: tuple[AssistantTurn, ...] = (),
    ) -> Iterator[AssistantStreamEvent]:
        yield from self._stream_message(
            surface="dashboard",
            actor_id="dashboard",
            message=message,
            history=history,
            authorized=True,
        )

    def handle_telegram_message(self, chat_id: str, message: str) -> AssistantResponse:
        if not self._is_authorized_admin(chat_id):
            return AssistantResponse(
                f"Ask the primary admin to approve your Telegram chat ID.\nYour chat ID: {chat_id}"
            )
        if self._is_confirmation_text(message):
            return self.confirm(chat_id, surface="telegram")
        return self._handle_message(
            surface="telegram",
            actor_id=chat_id,
            message=message,
            history=(),
            authorized=True,
        )

    def stream_telegram_message(self, chat_id: str, message: str) -> Iterator[AssistantStreamEvent]:
        if not self._is_authorized_admin(chat_id):
            yield AssistantStreamEvent(
                "final",
                f"Ask the primary admin to approve your Telegram chat ID.\nYour chat ID: {chat_id}",
            )
            return
        if self._is_confirmation_text(message):
            result = self.confirm(chat_id, surface="telegram")
            yield AssistantStreamEvent(
                "final",
                result.message,
                requires_confirmation=result.requires_confirmation,
                confirmation_id=result.confirmation_id,
            )
            return
        yield from self._stream_message(
            surface="telegram",
            actor_id=chat_id,
            message=message,
            history=(),
            authorized=True,
        )

    def confirm(self, confirmation_id: str, surface: str = "dashboard") -> AssistantResponse:
        self._purge_expired_confirmations()
        pending = self.pending_confirmations.pop(confirmation_id, None)
        if not pending or pending.surface != surface:
            return AssistantResponse("There is no pending assistant action to confirm.")
        result = self.remote_control.handle_authorized(pending.command)
        return AssistantResponse(_format_remote_result_plain(result))

    def _handle_message(
        self,
        surface: str,
        actor_id: str,
        message: str,
        history: tuple[AssistantTurn, ...],
        authorized: bool,
    ) -> AssistantResponse:
        if not message.strip():
            return AssistantResponse("Send a message about AquaTrack status, incidents, or controls.")
        if not authorized:
            return AssistantResponse("You are not authorized to control AquaTrack.")

        snapshot = self.dashboard_reader.get_dashboard_snapshot()
        reply = self.assistant.complete(
            AssistantContext(
                surface=surface,
                user_message=message,
                history=history[-8:],
                dashboard_snapshot=snapshot.to_dict(),
            )
        )
        return self._response_from_reply(surface, actor_id, reply)

    def _stream_message(
        self,
        surface: str,
        actor_id: str,
        message: str,
        history: tuple[AssistantTurn, ...],
        authorized: bool,
    ) -> Iterator[AssistantStreamEvent]:
        if not message.strip():
            yield AssistantStreamEvent("final", "Send a message about AquaTrack status, incidents, or controls.")
            return
        if not authorized:
            yield AssistantStreamEvent("final", "You are not authorized to control AquaTrack.")
            return

        snapshot = self.dashboard_reader.get_dashboard_snapshot()
        reply = AssistantModelReply("")
        for event in self.assistant.stream(
            AssistantContext(
                surface=surface,
                user_message=message,
                history=history[-8:],
                dashboard_snapshot=snapshot.to_dict(),
            )
        ):
            if event.kind == "reasoning":
                yield AssistantStreamEvent("reasoning", event.message)
            elif event.kind == "delta":
                yield AssistantStreamEvent("delta", event.message)
            elif event.kind == "error":
                yield AssistantStreamEvent("error", event.message)
                return
            elif event.kind == "final":
                reply = AssistantModelReply(event.message, event.command)

        response = self._response_from_reply(surface, actor_id, reply)
        yield AssistantStreamEvent(
            "confirmation" if response.requires_confirmation else "final",
            response.message,
            requires_confirmation=response.requires_confirmation,
            confirmation_id=response.confirmation_id,
        )

    def _response_from_reply(self, surface: str, actor_id: str, reply: AssistantModelReply) -> AssistantResponse:
        command = _normalize_command(reply.command)
        if not command:
            return AssistantResponse(reply.message)
        if not _is_allowed_command(command):
            return AssistantResponse("I can only use approved AquaTrack actions for safety.")

        if _command_name(command) in READ_ONLY_COMMANDS:
            result = self.remote_control.handle_authorized(command)
            prefix = reply.message.strip()
            result_text = _format_remote_result_plain(result)
            return AssistantResponse(f"{prefix}\n\n{result_text}" if prefix else result_text)

        confirmation_id = token_urlsafe(12) if surface == "dashboard" else actor_id
        self.pending_confirmations[confirmation_id] = _PendingConfirmation(
            surface=surface,
            command=command,
            expires_at=datetime.now(UTC) + self.confirmation_ttl,
        )
        return AssistantResponse(
            f"{reply.message}\n\nConfirm this action: {command}",
            requires_confirmation=True,
            confirmation_id=confirmation_id,
        )

    def _is_authorized_admin(self, chat_id: str) -> bool:
        return self._is_primary_admin(chat_id) or self.remote_access_store.is_telegram_admin(chat_id)

    def _is_primary_admin(self, chat_id: str) -> bool:
        return bool(self.primary_admin_chat_id) and chat_id == self.primary_admin_chat_id

    def _is_confirmation_text(self, message: str) -> bool:
        return message.strip().lower() in {"yes", "y", "confirm", "ok"}

    def _purge_expired_confirmations(self) -> None:
        now = datetime.now(UTC)
        expired = [key for key, value in self.pending_confirmations.items() if value.expires_at < now]
        for key in expired:
            self.pending_confirmations.pop(key, None)


class _PendingConfirmation:
    def __init__(self, surface: str, command: str, expires_at: datetime):
        self.surface = surface
        self.command = command
        self.expires_at = expires_at


def _normalize_command(command: str | None) -> str | None:
    if not command:
        return None
    value = command.strip()
    if not value:
        return None
    return value if value.startswith("/") else f"/{value}"


def _command_name(command: str) -> str:
    return command.split()[0].split("@", 1)[0].lower()


def _is_allowed_command(command: str) -> bool:
    name = _command_name(command)
    if name not in ALLOWED_COMMANDS:
        return False
    if name == "/set_temp":
        parts = command.split()
        return len(parts) == 3 and _is_number(parts[1]) and _is_number(parts[2])
    if name == "/set_water":
        parts = command.split()
        return len(parts) == 2 and parts[1].isdigit()
    return len(command.split()) == 1


def _is_number(value: str) -> bool:
    try:
        float(value)
        return True
    except ValueError:
        return False


def _format_remote_result_plain(result: RemoteCommandResult) -> str:
    lines = [result.title]
    for line in result.lines:
        if line.kind in {"field", "code_field"}:
            label, value = line.values
            lines.append(f"{label}: {value}")
        elif line.kind == "incident":
            timestamp, severity, incident_type, message = line.values
            lines.append(f"{timestamp} {severity} {incident_type}: {message}")
        elif line.kind == "history":
            timestamp, temperature, humidity, water_level = line.values
            lines.append(f"{timestamp} {temperature} C, {humidity}%, water {water_level}")
        else:
            lines.append(line.values[0] if line.values else "")
    return "\n".join(lines)
