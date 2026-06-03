from dataclasses import dataclass


@dataclass(frozen=True)
class SystemSettings:
    temp_min: float
    temp_max: float
    water_threshold: int
    manual_mode: bool
    manual_led: bool
    manual_buzzer: bool


@dataclass(frozen=True)
class DashboardSettings:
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


@dataclass(frozen=True)
class ControlSettings:
    temp_min: float
    temp_max: float
    water_threshold: int
    manual_mode: bool
    manual_led: bool
    manual_buzzer: bool


@dataclass
class TelemetryState:
    temperature: float = 25.0
    humidity: float = 0.0
    water_level: int = 500
    dht_healthy: bool = False
    water_healthy: bool = False


@dataclass(frozen=True)
class AutomationState:
    temp_alert: bool
    water_alert: bool
    hardware_fault: bool
    manual_mode: bool
    led_command: bool
    buzzer_command: bool
