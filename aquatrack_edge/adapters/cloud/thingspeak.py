import logging
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from aquatrack_edge.config.settings import ThingSpeakSettings, is_placeholder_value


logger = logging.getLogger("AquaTrack.ThingSpeak")
THINGSPEAK_UPDATE_URL = "https://api.thingspeak.com/update"


class ThingSpeakUploader:
    def __init__(self, settings: ThingSpeakSettings):
        self.settings = settings
        self.last_upload_at = 0.0

    def configured(self) -> bool:
        return (
            self.settings.enabled
            and not is_placeholder_value(self.settings.channel_id)
            and not is_placeholder_value(self.settings.write_api_key)
        )

    def upload_telemetry(self, temperature, humidity, water_level, alert_state) -> bool:
        if not self.settings.enabled:
            return False

        if is_placeholder_value(self.settings.channel_id) or is_placeholder_value(self.settings.write_api_key):
            logger.warning("ThingSpeak upload skipped because cloud credentials are missing or placeholders.")
            return False

        now = time.time()
        if now - self.last_upload_at < self.settings.upload_interval:
            return False

        self.last_upload_at = now
        payload = {
            "api_key": self.settings.write_api_key,
            "field1": round(float(temperature), 2),
            "field2": round(float(humidity), 2),
            "field3": int(water_level),
            "field4": 1 if alert_state else 0,
        }

        try:
            request = Request(
                THINGSPEAK_UPDATE_URL,
                data=urlencode(payload).encode("utf-8"),
                method="POST",
            )
            with urlopen(request, timeout=10) as response:
                body = response.read().decode("utf-8").strip()

            if body.isdigit() and int(body) > 0:
                logger.info(f"ThingSpeak cloud upload accepted as entry {body}.")
                return True

            logger.error(f"ThingSpeak cloud upload rejected with response: {body!r}")
            return False
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            logger.error(f"ThingSpeak cloud upload failed: {exc}")
            return False
