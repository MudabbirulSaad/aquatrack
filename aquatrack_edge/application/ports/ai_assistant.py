from typing import Protocol

from collections.abc import Iterator

from aquatrack_edge.application.dto.assistant import AssistantContext, AssistantModelReply, AssistantModelStreamEvent


class AiAssistant(Protocol):
    def complete(self, context: AssistantContext) -> AssistantModelReply:
        ...

    def stream(self, context: AssistantContext) -> Iterator[AssistantModelStreamEvent]:
        ...
