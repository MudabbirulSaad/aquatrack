import json
import logging
from collections.abc import Iterator

from groq import APIError, Groq

from aquatrack_edge.application.dto.assistant import AssistantContext, AssistantModelReply, AssistantModelStreamEvent
from aquatrack_edge.config.settings import AiSettings, is_placeholder_value


logger = logging.getLogger("AquaTrack.GroqAssistant")


class GroqAssistant:
    def __init__(self, settings: AiSettings):
        self.settings = settings

    def complete(self, context: AssistantContext) -> AssistantModelReply:
        if not self.settings.enabled or is_placeholder_value(self.settings.groq_api_key):
            return AssistantModelReply(
                "The AquaTrack AI assistant is not configured. Add a Groq API key to the edge .env file."
            )

        try:
            client = Groq(api_key=self.settings.groq_api_key, timeout=self.settings.timeout)
            response = client.chat.completions.create(
                model=self.settings.groq_model,
                temperature=0.2,
                response_format={"type": "json_object"},
                include_reasoning=True,
                reasoning_effort=self.settings.reasoning_effort,
                messages=_messages(context),
            )
        except (APIError, TimeoutError, json.JSONDecodeError) as exc:
            logger.error(f"Groq assistant request failed: {exc}")
            return AssistantModelReply("The AI assistant is unavailable right now. Try again shortly.")

        return _parse_response(response)

    def stream(self, context: AssistantContext) -> Iterator[AssistantModelStreamEvent]:
        if not self.settings.enabled or is_placeholder_value(self.settings.groq_api_key):
            yield AssistantModelStreamEvent(
                "final",
                "The AquaTrack AI assistant is not configured. Add a Groq API key to the edge .env file.",
            )
            return

        try:
            client = Groq(api_key=self.settings.groq_api_key, timeout=self.settings.timeout)
            chunks = client.chat.completions.create(
                model=self.settings.groq_model,
                temperature=0.2,
                response_format={"type": "json_object"},
                include_reasoning=True,
                reasoning_effort=self.settings.reasoning_effort,
                messages=_messages(context),
                stream=True,
            )
            content_parts = []
            for chunk in chunks:
                reasoning = _chunk_reasoning(chunk)
                if reasoning:
                    yield AssistantModelStreamEvent("reasoning", reasoning)
                content = _chunk_content(chunk)
                if content:
                    content_parts.append(content)
            reply = _parse_content("".join(content_parts))
        except (APIError, TimeoutError, json.JSONDecodeError) as exc:
            logger.error(f"Groq assistant stream failed: {exc}")
            yield AssistantModelStreamEvent("error", "The AI assistant is unavailable right now. Try again shortly.")
            return

        yield AssistantModelStreamEvent("final", reply.message, reply.command)


def _messages(context: AssistantContext) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": _system_prompt()},
        {"role": "user", "content": _context_prompt(context)},
    ]


def _system_prompt() -> str:
    return (
        "You are AquaTrack Assistant for an IoT aquarium monitoring system. "
        "Return only valid JSON with keys: message and command. "
        "message is a concise natural-language reply. "
        "command is null or one approved command string. "
        "Approved commands are: /status, /settings, /incidents, /history, /manual, /auto, "
        "/led_on, /led_off, /buzzer_on, /buzzer_off, /set_temp <min> <max>, /set_water <threshold>. "
        "Never invent commands. Never return SQL, code, shell commands, secrets, or API keys. "
        "For normal conversation, explain using the provided dashboard context and set command to null. "
        "For a requested AquaTrack action, choose exactly one approved command. "
        "When diagnosing the dashboard, treat current_reading and settings as the current truth. "
        "Treat history and incidents as historical evidence unless current_reading or settings confirm the same issue. "
        "Do not call a value missing when the current_reading contains that value."
    )


def _context_prompt(context: AssistantContext) -> str:
    history = [{"role": turn.role, "content": turn.content} for turn in context.history]
    return json.dumps(
        {
            "surface": context.surface,
            "user_message": context.user_message,
            "recent_history": history,
            "dashboard_snapshot": _assistant_dashboard_snapshot(context.dashboard_snapshot),
        },
        default=str,
    )


def _assistant_dashboard_snapshot(snapshot: dict | None) -> dict | None:
    if not isinstance(snapshot, dict):
        return None

    return _drop_nulls({
        "current_reading": _drop_nulls(snapshot.get("live")),
        "settings": _drop_nulls(snapshot.get("settings")),
        "analytics": _drop_nulls(snapshot.get("analytics")),
        "recent_history": [_drop_nulls(point) for point in (snapshot.get("history") or [])[-10:]],
        "recent_incidents": [_drop_nulls(incident) for incident in (snapshot.get("incidents") or [])[:8]],
        "interpretation_rules": [
            "current_reading is the live dashboard state",
            "settings define alert thresholds and hardware status",
            "recent_history is historical chart data, not the current sensor state",
            "recent_incidents are past log entries; only report them as current faults when settings or current_reading confirm them",
            "omitted fields are unavailable in that historical row and must not override current_reading",
        ],
    })


def _drop_nulls(value):
    if isinstance(value, dict):
        return {key: _drop_nulls(item) for key, item in value.items() if item is not None}
    if isinstance(value, list):
        return [_drop_nulls(item) for item in value]
    return value


def _parse_response(response) -> AssistantModelReply:
    content = response.choices[0].message.content or ""
    return _parse_content(content)


def _parse_content(content: str) -> AssistantModelReply:
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        logger.warning("Groq assistant returned non-JSON content.")
        return AssistantModelReply("I could not interpret that assistant response safely.")

    message = str(parsed.get("message") or "I could not produce a useful response.")
    command = parsed.get("command")
    if command is not None:
        command = str(command)
    return AssistantModelReply(message=message, command=command)


def _chunk_content(chunk) -> str:
    choices = getattr(chunk, "choices", None) or []
    if not choices:
        return ""
    delta = getattr(choices[0], "delta", None)
    return getattr(delta, "content", None) or ""


def _chunk_reasoning(chunk) -> str:
    choices = getattr(chunk, "choices", None) or []
    if not choices:
        return ""
    delta = getattr(choices[0], "delta", None)
    return getattr(delta, "reasoning", None) or ""
