"""AI coordinator stub for Phase 1 foundation."""

from app.core.config import Settings


class AICoordinator:
    """Coordinates specialist analysis agents.

    Phase 1 only exposes readiness. Agent graph wiring lands in Phase 6.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.agents = (
            "bug",
            "security",
            "performance",
            "architecture",
            "code_quality",
            "documentation",
            "test",
        )

    def status(self) -> dict[str, object]:
        return {
            "ready": True,
            "agents": list(self.agents),
            "openai_configured": self.settings.openai_configured,
            "model": self.settings.openai_model if self.settings.openai_configured else None,
        }
