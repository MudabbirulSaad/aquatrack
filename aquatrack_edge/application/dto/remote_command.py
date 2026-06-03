from dataclasses import dataclass


@dataclass(frozen=True)
class RemoteLine:
    kind: str
    values: tuple[str, ...]


@dataclass(frozen=True)
class RemoteCommandResult:
    title: str
    lines: tuple[RemoteLine, ...] = ()


def text(value: str) -> RemoteLine:
    return RemoteLine("text", (value,))


def field(label: str, value: object) -> RemoteLine:
    return RemoteLine("field", (label, str(value)))


def code_field(label: str, value: object) -> RemoteLine:
    return RemoteLine("code_field", (label, str(value)))


def command_help(command: str, description: str) -> RemoteLine:
    return RemoteLine("command", (command, description))


def incident_line(timestamp: object, severity: object, incident_type: object, message: object) -> RemoteLine:
    return RemoteLine("incident", (str(timestamp), str(severity), str(incident_type), str(message)))


def history_line(timestamp: object, temperature: object, humidity: object, water_level: object) -> RemoteLine:
    return RemoteLine("history", (str(timestamp), str(temperature), str(humidity), str(water_level)))
