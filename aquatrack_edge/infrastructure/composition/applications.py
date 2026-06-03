from aquatrack_edge.adapters.ai.groq_assistant import GroqAssistant
from aquatrack_edge.application.use_cases.dashboard import DashboardUseCases
from aquatrack_edge.application.use_cases.handle_assistant_message import HandleAssistantMessage
from aquatrack_edge.application.use_cases.handle_remote_command import HandleRemoteCommand
from aquatrack_edge.config.settings import Settings
from aquatrack_edge.infrastructure.composition.db import PersistenceAdapters


def build_dashboard_application(persistence: PersistenceAdapters) -> DashboardUseCases:
    return DashboardUseCases(
        dashboard_reader=persistence.dashboard_reader,
        settings_store=persistence.settings_repository,
        incident_repository=persistence.incident_repository,
    )


def build_remote_control_application(
    persistence: PersistenceAdapters,
    settings: Settings,
) -> HandleRemoteCommand:
    return HandleRemoteCommand(
        dashboard_reader=persistence.dashboard_reader,
        settings_store=persistence.settings_repository,
        incident_repository=persistence.incident_repository,
        telemetry_repository=persistence.telemetry_repository,
        remote_access_store=persistence.telegram_access_repository,
        primary_admin_chat_id=settings.telegram.primary_admin_chat_id,
    )


def build_assistant_application(
    persistence: PersistenceAdapters,
    settings: Settings,
) -> HandleAssistantMessage:
    remote_control = build_remote_control_application(persistence, settings)
    return HandleAssistantMessage(
        assistant=GroqAssistant(settings.ai),
        dashboard_reader=persistence.dashboard_reader,
        remote_control=remote_control,
        remote_access_store=persistence.telegram_access_repository,
        primary_admin_chat_id=settings.telegram.primary_admin_chat_id,
        confirmation_ttl_seconds=settings.ai.confirmation_ttl_seconds,
    )
