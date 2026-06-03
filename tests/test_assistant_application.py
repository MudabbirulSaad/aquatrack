from aquatrack_edge.application.dto.assistant import AssistantModelReply, AssistantModelStreamEvent
from aquatrack_edge.application.dto.dashboard import DashboardSettingsView, DashboardSnapshot, TelemetrySample
from aquatrack_edge.application.dto.remote_command import RemoteCommandResult, field
from aquatrack_edge.application.use_cases.handle_assistant_message import HandleAssistantMessage


class FakeAssistant:
    def __init__(self, reply):
        self.reply = reply

    def complete(self, context):
        self.context = context
        return self.reply

    def stream(self, context):
        self.context = context
        yield AssistantModelStreamEvent("reasoning", "Checking dashboard context.")
        yield AssistantModelStreamEvent("final", self.reply.message, self.reply.command)


class FakeDashboardReader:
    def get_dashboard_snapshot(self):
        return DashboardSnapshot(
            live=TelemetrySample(temperature=27.5, humidity=42.0, water_level=120, timestamp="10:00:00"),
            analytics=None,
            history=(),
            settings=DashboardSettingsView(
                temp_min=22,
                temp_max=28,
                chart_min=20,
                chart_max=35,
                water_threshold=100,
                manual_mode=False,
                manual_led=False,
                manual_buzzer=False,
                dht_status=True,
                water_status=True,
            ),
            incidents=(),
        )


class FakeRemoteControl:
    def __init__(self):
        self.commands = []

    def handle_authorized(self, message):
        self.commands.append(message)
        return RemoteCommandResult("Command result", (field("Command", message),))


class FakeRemoteAccessStore:
    def __init__(self, admins=None):
        self.admins = set(admins or [])

    def is_telegram_admin(self, chat_id):
        return chat_id in self.admins


def build_application(reply, admins=None):
    remote_control = FakeRemoteControl()
    application = HandleAssistantMessage(
        assistant=FakeAssistant(reply),
        dashboard_reader=FakeDashboardReader(),
        remote_control=remote_control,
        remote_access_store=FakeRemoteAccessStore(admins),
        primary_admin_chat_id="1",
        confirmation_ttl_seconds=120,
    )
    return application, remote_control


def test_dashboard_read_only_command_executes_without_confirmation():
    application, remote_control = build_application(AssistantModelReply("Checking status.", "/status"))

    result = application.handle_dashboard_message("how is the system?")

    assert result.requires_confirmation is False
    assert "Checking status." in result.message
    assert "Command: /status" in result.message
    assert remote_control.commands == ["/status"]


def test_dashboard_control_command_requires_confirmation_before_execution():
    application, remote_control = build_application(AssistantModelReply("I can turn the LED on.", "/led_on"))

    proposed = application.handle_dashboard_message("turn led on")
    confirmed = application.confirm(proposed.confirmation_id)

    assert proposed.requires_confirmation is True
    assert proposed.confirmation_id
    assert remote_control.commands == ["/led_on"]
    assert "Command: /led_on" in confirmed.message


def test_telegram_assistant_rejects_unapproved_user():
    application, remote_control = build_application(AssistantModelReply("Checking status.", "/status"))

    result = application.handle_telegram_message("2", "how is the system?")

    assert "approve your Telegram chat ID" in result.message
    assert remote_control.commands == []


def test_telegram_admin_can_confirm_control_command():
    application, remote_control = build_application(AssistantModelReply("I can switch to manual mode.", "/manual"), admins={"2"})

    proposed = application.handle_telegram_message("2", "switch to manual")
    confirmed = application.handle_telegram_message("2", "yes")

    assert proposed.requires_confirmation is True
    assert remote_control.commands == ["/manual"]
    assert "Command: /manual" in confirmed.message


def test_dashboard_stream_control_command_requires_confirmation():
    application, remote_control = build_application(AssistantModelReply("I can turn the LED off.", "/led_off"))

    events = list(application.stream_dashboard_message("turn off led"))

    assert events[0].kind == "reasoning"
    assert events[-1].kind == "confirmation"
    assert events[-1].requires_confirmation is True
    assert events[-1].confirmation_id
    assert "Confirm this action: /led_off" in events[-1].message
    assert remote_control.commands == []
