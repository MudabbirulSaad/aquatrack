from aquatrack_edge.adapters.cloud.telegram import TelegramNotifier
from aquatrack_edge.adapters.cloud.thingspeak import ThingSpeakUploader
from aquatrack_edge.adapters.messaging.mqtt_client import MqttPublisher
from aquatrack_edge.adapters.serial.arduino_gateway import ArduinoGateway
from aquatrack_edge.application.use_cases.process_telemetry import ProcessTelemetry
from aquatrack_edge.config.settings import Settings
from aquatrack_edge.infrastructure.composition.db import build_persistence
from aquatrack_edge.infrastructure.runtime.edge_controller import EdgeRuntimeController


def build_edge_controller(settings: Settings) -> EdgeRuntimeController:
    persistence = build_persistence(settings.database, owner="edge-controller")
    mqtt_publisher = MqttPublisher(settings.mqtt).connect()
    return EdgeRuntimeController(
        database_connection=persistence.connection,
        settings_store=persistence.settings_repository,
        device_gateway=ArduinoGateway(settings.serial),
        telemetry_processor=ProcessTelemetry(
            telemetry_repository=persistence.telemetry_repository,
            incident_repository=persistence.incident_repository,
            mqtt_publisher=mqtt_publisher,
            incident_notifier=TelegramNotifier(settings.telegram),
            cloud_uploader=ThingSpeakUploader(settings.thingspeak),
        ),
    )
