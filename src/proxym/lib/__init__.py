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

from proxym.lib._tickets import TicketManager
from proxym.lib._tools import ToolRunner
from proxym.lib._llm import LLMClient
from proxym.lib._jobs import JobManager
from proxym.lib._github import (
    GitHubManager,
    GitHubSyncManager,
    GitLabManager,
    JiraManager,
    UniversalSyncManager,
    SyncResult,
)
from proxym.lib._analysis import (
    CIIntegration,
    FileAnalyzer,
    TestResult,
    BugReport,
    CodeIssue,
)
from proxym.lib._llx import (
    LlxClient,
    UnifiedLLM,
    ProjectMetrics,
    ModelSelectionResult,
)
from proxym.lib._strategy import (
    StrategyRunner,
    StrategyImporter,
    StrategyTaskResult,
    SprintResult,
    StrategyExecutionResult,
)
from proxym.lib._importer import (
    UnifiedImporter,
    ImportResult,
)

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

__version__ = "0.1.0"
