import json
import logging

from aquatrack_edge.config.settings import MqttSettings

try:
    import paho.mqtt.client as mqtt
except ImportError:
    mqtt = None


logger = logging.getLogger("AquaTrack.MQTT")


class MqttPublisher:
    def __init__(self, settings: MqttSettings):
        self.settings = settings
        self.client = None

    def connect(self):
        if not self.settings.enabled:
            logger.info("MQTT disabled by configuration.")
            return self

        if mqtt is None:
            logger.warning("MQTT enabled but paho-mqtt is not installed.")
            return self

        try:
            client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id=self.settings.client_id,
            )

            def on_connect(client, userdata, flags, reason_code, properties):
                if reason_code == 0:
                    logger.info(f"Connected to MQTT broker at {self.settings.host}:{self.settings.port}")
                else:
                    logger.error(f"MQTT connection failed with reason code {reason_code}")

            def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
                logger.warning(f"Disconnected from MQTT broker: {reason_code}")

            client.on_connect = on_connect
            client.on_disconnect = on_disconnect
            client.reconnect_delay_set(min_delay=1, max_delay=30)
            client.connect_async(self.settings.host, self.settings.port, keepalive=30)
            client.loop_start()
            self.client = client
        except Exception as exc:
            logger.error(f"MQTT setup failed: {exc}")

        return self

    def publish(self, topic_name: str, payload: dict, retain: bool = False) -> None:
        if self.client is None:
            return

        try:
            self.client.publish(
                self._topic(topic_name),
                json.dumps(payload),
                qos=0,
                retain=retain,
            )
        except Exception as exc:
            logger.error(f"MQTT publish failed on {topic_name}: {exc}")

    def _topic(self, name: str) -> str:
        return f"{self.settings.topic_prefix}/{name}"
