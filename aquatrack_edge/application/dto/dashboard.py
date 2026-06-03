from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class TelemetrySample:
    temperature: float | None
    humidity: float | None = None
    water_level: int | None = None
    timestamp: datetime | str | None = None

    @classmethod
    def from_mapping(cls, value: dict[str, Any] | None) -> "TelemetrySample | None":
        if not value:
            return None
        return cls(
            temperature=value.get("temperature"),
            humidity=value.get("humidity"),
            water_level=value.get("water_level"),
            timestamp=value.get("timestamp"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DashboardAnalytics:
    avg_temp: float | None
    max_temp: float | None
    min_temp: float | None

    @classmethod
    def from_mapping(cls, value: dict[str, Any] | None) -> "DashboardAnalytics | None":
        if not value:
            return None
        return cls(
            avg_temp=value.get("avg_temp"),
            max_temp=value.get("max_temp"),
            min_temp=value.get("min_temp"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DashboardSettingsView:
    temp_min: float
    temp_max: float
    chart_min: float
    chart_max: float
    water_threshold: int
    manual_mode: bool
    manual_led: bool
    manual_buzzer: bool
    dht_status: bool
    water_status: bool

    @classmethod
    def from_mapping(cls, value: dict[str, Any] | None) -> "DashboardSettingsView | None":
        if not value:
            return None
        return cls(
            temp_min=float(value["temp_min"]),
            temp_max=float(value["temp_max"]),
            chart_min=float(value["chart_min"]),
            chart_max=float(value["chart_max"]),
            water_threshold=int(value["water_threshold"]),
            manual_mode=bool(value["manual_mode"]),
            manual_led=bool(value["manual_led"]),
            manual_buzzer=bool(value["manual_buzzer"]),
            dht_status=bool(value["dht_status"]),
            water_status=bool(value["water_status"]),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class IncidentSummary:
    id: str | None
    type: str
    severity: str
    message: str
    timestamp: datetime | str | None

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> "IncidentSummary":
        return cls(
            id=str(value["id"]) if "id" in value and value["id"] is not None else None,
            type=str(value["type"]),
            severity=str(value["severity"]),
            message=str(value["message"]),
            timestamp=value.get("timestamp"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DashboardSnapshot:
    live: TelemetrySample | None
    analytics: DashboardAnalytics | None
    history: tuple[TelemetrySample, ...]
    settings: DashboardSettingsView | None
    incidents: tuple[IncidentSummary, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "live": self.live.to_dict() if self.live else None,
            "analytics": self.analytics.to_dict() if self.analytics else None,
            "history": [sample.to_dict() for sample in self.history],
            "settings": self.settings.to_dict() if self.settings else None,
            "incidents": [incident.to_dict() for incident in self.incidents],
        }
