from aquatrack_edge.application.dto.dashboard import DashboardSnapshot
from aquatrack_edge.application.use_cases.dashboard import DashboardUseCases
from aquatrack_edge.domain.models import ControlSettings, DashboardSettings


class FakeDashboardReader:
    def get_dashboard_snapshot(self):
        return DashboardSnapshot(live=None, analytics=None, history=(), settings=None, incidents=())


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


def test_update_settings_saves_settings_and_records_system_events():
    settings_repository = FakeSettingsRepository()
    incident_repository = FakeIncidentRepository()
    application = DashboardUseCases(FakeDashboardReader(), settings_repository, incident_repository)

    next_settings = DashboardSettings(
        temp_min=20,
        temp_max=30,
        chart_min=18,
        chart_max=35,
        water_threshold=200,
        manual_mode=True,
        manual_led=True,
        manual_buzzer=False,
        dht_status=True,
        water_status=True,
    )

    application.update_settings(next_settings)

    assert settings_repository.saved == next_settings
    assert "System mode changed to MANUAL." in incident_repository.messages
    assert "Water threshold adjusted to 200 (was 100)." in incident_repository.messages
