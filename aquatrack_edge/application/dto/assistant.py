from dataclasses import dataclass


@dataclass(frozen=True)
class AssistantTurn:
    role: str
    content: str


@dataclass(frozen=True)
class AssistantContext:
    surface: str
    user_message: str
    history: tuple[AssistantTurn, ...] = ()
    dashboard_snapshot: dict | None = None


@dataclass(frozen=True)
class AssistantModelReply:
    message: str
    command: str | None = None


@dataclass(frozen=True)
class AssistantModelStreamEvent:
    kind: str
    message: str = ""
    command: str | None = None


@dataclass(frozen=True)
class AssistantResponse:
    message: str
    requires_confirmation: bool = False
    confirmation_id: str | None = None


@dataclass(frozen=True)
class AssistantStreamEvent:
    kind: str
    message: str = ""
    requires_confirmation: bool = False
    confirmation_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "message": self.message,
            "requires_confirmation": self.requires_confirmation,
            "confirmation_id": self.confirmation_id,
        }
