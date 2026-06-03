from aquatrack_edge.application.use_cases.process_telemetry import ProcessTelemetry
from aquatrack_edge.domain.models import SystemSettings, TelemetryState


class FakeTelemetryRepository:
    def __init__(self):
        self.health = None
        self.logs = []

    def update_sensor_health(self, dht_healthy, water_healthy):
        self.health = (dht_healthy, water_healthy)

    def insert_sensor_log(self, telemetry):
        self.logs.append(telemetry)

    def get_recent_history(self, limit=5):
        return []


class FakeIncidentRepository:
    def __init__(self):
        self.incidents = []

    def insert_incident(self, incident_type, severity, message):
        self.incidents.append((incident_type, severity, message))

    def append_system_events(self, messages):
        pass

    def get_recent_incidents(self, limit=5):
        return []


class FakeMqttPublisher:
    def __init__(self):
        self.published = []

    def publish(self, topic_name, payload, retain=False):
        self.published.append((topic_name, payload, retain))


class FakeIncidentNotifier:
    def __init__(self):
        self.sent = []

    def send_incident(self, incident_type, severity, message):
        self.sent.append((incident_type, severity, message))
        return True


class FakeCloudUploader:
    def __init__(self):
        self.uploads = []

    def upload_telemetry(self, temperature, humidity, water_level, alert_state):
        self.uploads.append((temperature, humidity, water_level, alert_state))
        return True


def build_processor():
    telemetry_repository = FakeTelemetryRepository()
    incident_repository = FakeIncidentRepository()
    mqtt = FakeMqttPublisher()
    notifier = FakeIncidentNotifier()
    uploader = FakeCloudUploader()
    processor = ProcessTelemetry(
        telemetry_repository=telemetry_repository,
        incident_repository=incident_repository,
        mqtt_publisher=mqtt,
        incident_notifier=notifier,
        cloud_uploader=uploader,
    )
    return processor, telemetry_repository, incident_repository, mqtt, notifier, uploader


def test_process_telemetry_detects_low_water_and_publishes_status():
    processor, telemetry_repository, incident_repository, mqtt, notifier, uploader = build_processor()

    result = processor.execute(
        telemetry=TelemetryState(temperature=25, humidity=40, water_level=50, dht_healthy=True, water_healthy=True),
        settings=SystemSettings(
            temp_min=22,
            temp_max=28,
            water_threshold=100,
            manual_mode=False,
            manual_led=False,
            manual_buzzer=False,
        ),
        previous_alert_state={"temp_alert": False, "water_alert": False, "manual_mode": False, "hardware_fault": False},
        previous_status=None,
        serial_connected=True,
        current_time=1000,
    )

    assert telemetry_repository.health == (True, True)
    assert result.automation.water_alert is True
    assert result.automation.led_command is True
    assert incident_repository.incidents[0][0] == "alert"
    assert "Low water volume" in incident_repository.incidents[0][2]
    assert notifier.sent == incident_repository.incidents
    assert uploader.uploads == [(25, 40, 50, True)]
    assert mqtt.published[-1][0] == "status"
    assert mqtt.published[-1][1]["water_alert"] is True
    assert mqtt.published[-1][2] is True


def test_process_telemetry_respects_manual_commands_without_new_status_publish():
    processor, _, incident_repository, mqtt, _, _ = build_processor()
    telemetry = TelemetryState(temperature=25, humidity=40, water_level=200, dht_healthy=True, water_healthy=True)
    settings = SystemSettings(
        temp_min=22,
        temp_max=28,
        water_threshold=100,
        manual_mode=True,
        manual_led=True,
        manual_buzzer=False,
    )
    previous_status = {
        "serial_connected": True,
        "dht_ok": True,
        "water_ok": True,
        "temp_alert": False,
        "water_alert": False,
        "hardware_fault": False,
        "manual_mode": True,
        "led_command": True,
        "buzzer_command": False,
    }

    result = processor.execute(
        telemetry=telemetry,
        settings=settings,
        previous_alert_state={"temp_alert": False, "water_alert": False, "manual_mode": True, "hardware_fault": False},
        previous_status=previous_status,
        serial_connected=True,
        current_time=1000,
    )

    assert result.automation.led_command is True
    assert result.automation.buzzer_command is False
    assert incident_repository.incidents == []
    assert [topic for topic, _, _ in mqtt.published] == []
