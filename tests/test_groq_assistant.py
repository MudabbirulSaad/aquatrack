import json
from types import SimpleNamespace

from aquatrack_edge.adapters.ai import groq_assistant
from aquatrack_edge.adapters.ai.groq_assistant import GroqAssistant
from aquatrack_edge.application.dto.assistant import AssistantContext
from aquatrack_edge.config.settings import AiSettings


def test_groq_assistant_uses_official_sdk(monkeypatch):
    captured = {}

    class FakeCompletions:
        def create(self, **kwargs):
            captured["request"] = kwargs
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content=json.dumps({"message": "ok", "command": None}),
                        )
                    )
                ]
            )

    class FakeGroq:
        def __init__(self, api_key, timeout):
            captured["api_key"] = api_key
            captured["timeout"] = timeout
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(groq_assistant, "Groq", FakeGroq)
    assistant = GroqAssistant(
        AiSettings(
            enabled=True,
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-120b",
            timeout=10,
            reasoning_effort="low",
            confirmation_ttl_seconds=120,
        )
    )

    reply = assistant.complete(AssistantContext(surface="dashboard", user_message="status"))

    assert reply.message == "ok"
    assert captured["api_key"] == "test-key"
    assert captured["timeout"] == 10
    assert captured["request"]["model"] == "openai/gpt-oss-120b"
    assert captured["request"]["response_format"] == {"type": "json_object"}


def test_groq_assistant_context_keeps_current_values_authoritative(monkeypatch):
    captured = {}

    class FakeCompletions:
        def create(self, **kwargs):
            captured["request"] = kwargs
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content=json.dumps({"message": "ok", "command": None}),
                        )
                    )
                ]
            )

    class FakeGroq:
        def __init__(self, api_key, timeout):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(groq_assistant, "Groq", FakeGroq)
    assistant = GroqAssistant(
        AiSettings(
            enabled=True,
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-120b",
            timeout=10,
            reasoning_effort="low",
            confirmation_ttl_seconds=120,
        )
    )

    assistant.complete(
        AssistantContext(
            surface="dashboard",
            user_message="what is wrong?",
            dashboard_snapshot={
                "live": {
                    "temperature": 27.0,
                    "humidity": 16.0,
                    "water_level": 0,
                    "timestamp": "2026-06-03T15:53:34",
                },
                "settings": {
                    "temp_min": 22,
                    "temp_max": 28,
                    "water_threshold": 100,
                    "dht_status": True,
                    "water_status": True,
                },
                "history": [
                    {
                        "temperature": 27.0,
                        "humidity": None,
                        "water_level": 0,
                        "timestamp": "2026-06-03T15:53:32",
                    }
                ],
                "incidents": [],
            },
        )
    )

    user_prompt = captured["request"]["messages"][1]["content"]
    context = json.loads(user_prompt)

    dashboard_snapshot = context["dashboard_snapshot"]
    assert dashboard_snapshot["current_reading"]["humidity"] == 16.0
    assert "humidity" not in dashboard_snapshot["recent_history"][0]
    assert "current_reading is the live dashboard state" in dashboard_snapshot["interpretation_rules"]


def test_groq_assistant_stream_yields_safe_progress_and_final_reply(monkeypatch):
    class FakeCompletions:
        def create(self, **kwargs):
            assert kwargs["stream"] is True
            content = json.dumps({"message": "LED can be turned off.", "command": "/led_off"})
            return [
                SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=None, reasoning="Checking"))]),
                SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=None, reasoning=" command."))]),
                SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=content[:20], reasoning=None))]),
                SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=content[20:], reasoning=None))]),
            ]

    class FakeGroq:
        def __init__(self, api_key, timeout):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(groq_assistant, "Groq", FakeGroq)
    assistant = GroqAssistant(
        AiSettings(
            enabled=True,
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-120b",
            timeout=10,
            reasoning_effort="low",
            confirmation_ttl_seconds=120,
        )
    )

    events = list(assistant.stream(AssistantContext(surface="dashboard", user_message="turn led off")))

    assert events[0].kind == "reasoning"
    assert events[0].message == "Checking"
    assert events[1].message == " command."
    assert events[-1].kind == "final"
    assert events[-1].message == "LED can be turned off."
    assert events[-1].command == "/led_off"
