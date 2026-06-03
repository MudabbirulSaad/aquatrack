from aquatrack_edge.application.dto.remote_command import RemoteCommandResult, RemoteLine


MARKDOWN_V2_SPECIAL_CHARS = r"_*[]()~`>#+-=|{}.!"


def format_remote_command_result(result: RemoteCommandResult) -> str:
    lines = [_bold(result.title)]
    lines.extend(_format_line(line) for line in result.lines)
    return "\n".join(lines)


def format_command_failure() -> str:
    return "\n".join([
        _bold("AquaTrack command failed"),
        "Check the edge logs\\.",
    ])


def format_assistant_message(value: str) -> str:
    return _escape(value)


def _format_line(line: RemoteLine) -> str:
    if line.kind == "field":
        label, value = line.values
        return f"{_bold(label)}: {_escape(value)}"
    if line.kind == "code_field":
        label, value = line.values
        return f"{_bold(label)}: {_code(value)}"
    if line.kind == "command":
        command, description = line.values
        return f"{_code(command)} \\- {_escape(description)}"
    if line.kind == "incident":
        timestamp, severity, incident_type, message = line.values
        return f"{_code(timestamp)} {_bold(severity)} {_italic(incident_type)}: {_escape(message)}"
    if line.kind == "history":
        timestamp, temperature, humidity, water_level = line.values
        return f"{_code(timestamp)} {_escape(temperature)} C, {_escape(humidity)}%, water {_escape(water_level)}"
    return _escape(line.values[0] if line.values else "")


def _bold(value) -> str:
    return f"*{_escape(value)}*"


def _italic(value) -> str:
    return f"_{_escape(value)}_"


def _code(value) -> str:
    text = str(value).replace("\\", "\\\\").replace("`", "\\`")
    return f"`{text}`"


def _escape(value) -> str:
    text = str(value)
    escaped = []
    for character in text:
        if character == "\\":
            escaped.append("\\\\")
        elif character in MARKDOWN_V2_SPECIAL_CHARS:
            escaped.append(f"\\{character}")
        else:
            escaped.append(character)
    return "".join(escaped)
