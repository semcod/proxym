"""Proxym Library API - użycie bezpośrednie bez serwera HTTP.

Ten moduł udostępnia główne funkcjonalności proxym jako bibliotekę Python,
bez konieczności uruchamiania serwera HTTP.

Przykłady:
    >>> from proxym.lib import TicketManager, ToolRunner, LLMClient
    >>>
    >>> # Tickets bezpośrednio
    >>> tickets = TicketManager()
    >>> ticket = tickets.create("Naprawić bug", type_="bug")
    >>>
    >>> # Uruchomienie toola
    >>> tools = ToolRunner()
    >>> result = tools.run("aider", "Napisz testy")
    >>>
    >>> # LLM bezpośrednio
    >>> llm = LLMClient(model="cheap")
    >>> response = llm.chat("Cześć!")
    >>>
    >>> # GitHub integration via planfile
    >>> from proxym.lib import GitHubManager
    >>> github = GitHubManager(repo="owner/repo", token="ghp_...")
    >>> github.sync_ticket_to_github("TKT-123")
"""

from __future__ import annotations

from proxym.lib._analysis import (
    BugReport,
    CIIntegration,
    CodeIssue,
    FileAnalyzer,
    TestResult,
)
from proxym.lib._github import (
    GitHubManager,
    GitHubSyncManager,
    GitLabManager,
    JiraManager,
    SyncResult,
    UniversalSyncManager,
)
from proxym.lib._importer import (
    ImportResult,
    UnifiedImporter,
)
from proxym.lib._jobs import JobManager
from proxym.lib._llm import LLMClient
from proxym.lib._llx import (
    LlxClient,
    ModelSelectionResult,
    ProjectMetrics,
    UnifiedLLM,
)
from proxym.lib._strategy import (
    SprintResult,
    StrategyExecutionResult,
    StrategyImporter,
    StrategyRunner,
    StrategyTaskResult,
)
from proxym.lib._tickets import TicketManager
from proxym.lib._tools import ToolRunner

__all__ = [
    "TicketManager",
    "ToolRunner",
    "LLMClient",
    "JobManager",
    "GitHubManager",
    "GitHubSyncManager",
    "GitLabManager",
    "JiraManager",
    "UniversalSyncManager",
    "SyncResult",
    "CIIntegration",
    "FileAnalyzer",
    "TestResult",
    "BugReport",
    "CodeIssue",
    "LlxClient",
    "UnifiedLLM",
    "ProjectMetrics",
    "ModelSelectionResult",
    "StrategyRunner",
    "StrategyImporter",
    "StrategyTaskResult",
    "SprintResult",
    "StrategyExecutionResult",
    "UnifiedImporter",
    "ImportResult",
]

__version__ = "0.1.126"
