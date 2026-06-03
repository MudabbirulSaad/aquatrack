from aquatrack_edge.domain.models import ControlSettings, DashboardSettings


def describe_settings_changes(previous: ControlSettings | None, next_settings: DashboardSettings) -> list[str]:
    if previous is None:
        return []

    messages = []

    if previous.temp_min != next_settings.temp_min or previous.temp_max != next_settings.temp_max:
        messages.append(
            "Thermal boundaries updated to "
            f"{next_settings.temp_min:g}°C - {next_settings.temp_max:g}°C "
            f"(was {previous.temp_min:g}°C - {previous.temp_max:g}°C)."
        )

    if previous.water_threshold != next_settings.water_threshold:
        messages.append(
            f"Water threshold adjusted to {next_settings.water_threshold} "
            f"(was {previous.water_threshold})."
        )

    if bool(previous.manual_mode) != bool(next_settings.manual_mode):
        mode = "MANUAL" if next_settings.manual_mode else "AUTOMATIC"
        messages.append(f"System mode changed to {mode}.")
    elif next_settings.manual_mode:
        if bool(previous.manual_led) != bool(next_settings.manual_led):
            messages.append(f"Manual LED toggled {'ON' if next_settings.manual_led else 'OFF'}.")
        if bool(previous.manual_buzzer) != bool(next_settings.manual_buzzer):
            messages.append(f"Manual Alarm Buzzer toggled {'ON' if next_settings.manual_buzzer else 'OFF'}.")

    return messages
