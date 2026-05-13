"""External integrations module for GitHub, GitLab, and Jira."""

from __future__ import annotations

from proxym.external.config import (
    ExternalConfigManager,
    ProviderConfig,
    get_config_manager,
)
from proxym.external.providers import (
    BaseExternalProvider,
    ExternalIssue,
    ExternalProject,
    GitHubProvider,
    GitLabProvider,
    JiraProvider,
    get_provider,
)

__all__ = [
    "get_config_manager",
    "ProviderConfig",
    "ExternalConfigManager",
    "get_provider",
    "BaseExternalProvider",
    "GitHubProvider",
    "GitLabProvider",
    "JiraProvider",
    "ExternalProject",
    "ExternalIssue",
]
