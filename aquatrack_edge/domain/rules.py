from aquatrack_edge.domain.models import AutomationState, SystemSettings, TelemetryState


def evaluate_automation(telemetry: TelemetryState, settings: SystemSettings) -> AutomationState:
    temp_alert = (
        not telemetry.dht_healthy
        or telemetry.temperature < settings.temp_min
        or telemetry.temperature > settings.temp_max
    )
    water_alert = not telemetry.water_healthy or telemetry.water_level < settings.water_threshold
    hardware_fault = not telemetry.dht_healthy or not telemetry.water_healthy

    if settings.manual_mode:
        led_command = settings.manual_led
        buzzer_command = settings.manual_buzzer
    else:
        led_command = temp_alert or water_alert
        buzzer_command = temp_alert or water_alert

    return AutomationState(
        temp_alert=temp_alert,
        water_alert=water_alert,
        hardware_fault=hardware_fault,
        manual_mode=settings.manual_mode,
        led_command=led_command,
        buzzer_command=buzzer_command,
    )


def incident_transitions(current: AutomationState, previous: dict, telemetry: TelemetryState, settings: SystemSettings) -> list[tuple[str, str, str]]:
    incidents = []

    if current.temp_alert and not previous["temp_alert"]:
        incidents.append((
            "alert",
            "high",
            f"Thermal breach detected: {telemetry.temperature}\u00b0C is outside safe range ({settings.temp_min}-{settings.temp_max}\u00b0C).",
        ))
    elif not current.temp_alert and previous["temp_alert"]:
        incidents.append(("system", "low", "Thermal levels stabilized within safe parameters."))

    if current.water_alert and not previous["water_alert"]:
        incidents.append((
            "alert",
            "medium",
            f"Low water volume: Level {telemetry.water_level} below threshold {settings.water_threshold}.",
        ))
    elif not current.water_alert and previous["water_alert"]:
        incidents.append(("system", "low", "Water volume restored to optimal level."))

    if current.manual_mode and not previous["manual_mode"]:
        incidents.append(("system", "medium", "Manual System Override enabled by operator."))
        if current.temp_alert or current.water_alert:
            incidents.append(("system", "medium", "Alert Protocol suppressed due to System Override."))
    elif not current.manual_mode and previous["manual_mode"]:
        incidents.append(("system", "low", "System returned to Autonomous Operation Mode."))

    if current.hardware_fault and not previous["hardware_fault"]:
        incidents.append(("hardware", "high", "Hardware connection failure detected on sensor bus."))
    elif not current.hardware_fault and previous["hardware_fault"]:
        incidents.append(("system", "low", "All hardware interfaces re-established successfully."))

    return incidents
