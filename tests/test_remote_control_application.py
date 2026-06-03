from aquatrack_edge.application.dto.dashboard import DashboardSettingsView, DashboardSnapshot, TelemetrySample
from aquatrack_edge.application.use_cases.handle_remote_command import HandleRemoteCommand
from aquatrack_edge.domain.models import ControlSettings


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


class FakeSettingsRepository:
    def __init__(self):
        self.saved = None

    def get_control_settings(self):
        return ControlSettings(
            temp_min=22,
            temp_max=28,
            water_threshold=100,
            manual_mode=False,
            manual_led=False,
            manual_buzzer=False,
        )

    def save_dashboard_settings(self, settings):
        self.saved = settings


class FakeIncidentRepository:
    def __init__(self):
        self.messages = []

    def append_system_events(self, messages):
        self.messages.extend(messages)

    def get_recent_incidents(self, limit=5):
        return [{"timestamp": "10:00:00", "severity": "high", "type": "water", "message": "Low water"}]


class FakeTelemetryRepository:
    def get_recent_history(self, limit=5):
        return [{"timestamp": "10:00:00", "temperature": 27, "humidity": 40, "water_level": 120}]


class FakeTelegramAccessRepository:
    def __init__(self):
        self.admins = set()
        self.pins = {}

    def is_telegram_admin(self, chat_id):
        return chat_id in self.admins

    def add_telegram_admin(self, chat_id, approved_by):
        self.admins.add(chat_id)

    def save_telegram_approval_pin(self, chat_id, pin, created_by, expires_at):
        self.pins[(chat_id, pin)] = created_by

    def consume_telegram_approval_pin(self, chat_id, pin, now):
        return self.pins.pop((chat_id, pin), None)

    def purge_expired_telegram_pins(self, now):
        pass


def build_application(access=None, settings_repository=None):
    return HandleRemoteCommand(
        dashboard_reader=FakeDashboardReader(),
        settings_store=settings_repository or FakeSettingsRepository(),
        incident_repository=FakeIncidentRepository(),
        telemetry_repository=FakeTelemetryRepository(),
        remote_access_store=access or FakeTelegramAccessRepository(),
        primary_admin_chat_id="1",
    )


def test_non_admin_is_rejected_for_control_commands():
    result = build_application().handle("2", "/status")

    assert result.title == "Access denied"
    assert result.lines[1].values == ("Your chat ID", "2")


def test_primary_admin_can_create_pin_and_user_can_claim_admin_access():
    access = FakeTelegramAccessRepository()
    application = build_application(access=access)

    approval = application.handle("1", "/approve 2")
    pin_line = next(line for line in approval.lines if line.values[0] == "User command")
    pin = pin_line.values[1].split()[1]

    result = application.handle("2", f"/pin {pin}")

    assert result.title == "Access approved"
    assert "2" in access.admins


def test_manual_command_updates_settings_and_records_change():
    settings_repository = FakeSettingsRepository()
    access = FakeTelegramAccessRepository()
    access.admins.add("2")
    application = build_application(access=access, settings_repository=settings_repository)

    result = application.handle("2", "/manual")

    assert result.title == "Settings updated"
    assert settings_repository.saved.manual_mode is True
