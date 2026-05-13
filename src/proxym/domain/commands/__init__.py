"""Domain commands — intent objects for write operations."""

from proxym.domain.commands.project_commands import (
    AddProjectCommand,
    RemoveProjectCommand,
    ScanDirectoryCommand,
    UpdateProjectCommand,
)
from proxym.domain.commands.setup_commands import (
    ResetSetupChecklistCommand,
    ToggleSetupStepCommand,
)
from proxym.domain.commands.task_commands import (
    AssignTaskCommand,
    CompleteTaskCommand,
    CreateTaskCommand,
)
from proxym.domain.commands.user_commands import (
    CreateUserCommand,
    DeleteUserCommand,
    SyncGitUsersCommand,
    UpdateUserCommand,
)

__all__ = [
    "AddProjectCommand",
    "UpdateProjectCommand",
    "RemoveProjectCommand",
    "ScanDirectoryCommand",
    "ResetSetupChecklistCommand",
    "ToggleSetupStepCommand",
    "CreateTaskCommand",
    "AssignTaskCommand",
    "CompleteTaskCommand",
    "CreateUserCommand",
    "UpdateUserCommand",
    "DeleteUserCommand",
    "SyncGitUsersCommand",
]
