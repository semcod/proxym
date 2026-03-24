"""Domain handlers — business logic execution for commands and queries."""

from proxym.domain.handlers.project_handler import (
    ProjectCommandHandler,
    ProjectQueryHandler,
)

__all__ = [
    "ProjectCommandHandler",
    "ProjectQueryHandler",
]
