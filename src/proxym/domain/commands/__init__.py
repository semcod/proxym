"""Domain commands — intent objects for write operations."""

from proxym.domain.commands.project_commands import (
    AddProjectCommand,
    UpdateProjectCommand,
    RemoveProjectCommand,
    ScanDirectoryCommand,
)
from proxym.domain.commands.task_commands import (
    CreateTaskCommand,
    AssignTaskCommand,
    CompleteTaskCommand,
)

__all__ = [
    "AddProjectCommand",
    "UpdateProjectCommand",
    "RemoveProjectCommand",
    "ScanDirectoryCommand",
    "CreateTaskCommand",
    "AssignTaskCommand",
    "CompleteTaskCommand",
]
