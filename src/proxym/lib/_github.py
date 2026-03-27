"""GitHub integration via planfile backend with ticket synchronization.

This module provides a wrapper around planfile's GitHub integration,
enabling two-way sync between proxym tickets and GitHub issues.

Przykład:
    >>> from proxym.lib import GitHubManager, TicketManager
    >>> 
    >>> # Inicjalizacja
    >>> github = GitHubManager(repo="owner/repo", token="ghp_...")
    >>> tickets = TicketManager()
    >>> 
    >>> # Synchronizacja: ticket -> GitHub issue
    >>> issue = github.sync_ticket_to_github(ticket_id="TKT-123")
    >>> 
    >>> # Synchronizacja: GitHub issue -> ticket
    >>> ticket = github.sync_issue_to_ticket(issue_number=42)
    >>> 
    >>> # Dwukierunkowa synchronizacja
    >>> github.sync_bidirectional(ticket_id="TKT-123", issue_number=42)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

# Planfile integration
from planfile.integrations.github import GitHubBackend
from planfile.integrations.base import TicketRef, TicketStatus

# Proxym lib
from proxym.lib._tickets import TicketManager
from proxym.dashboard.tickets._models import Ticket, TicketType, TicketPriority, TicketStatus as TicketStatusEnum


@dataclass
class SyncResult:
    """Result of a synchronization operation."""
    success: bool
    ticket_id: str | None = None
    issue_number: int | None = None
    issue_url: str | None = None
    message: str = ""
    metadata: dict[str, Any] | None = None


class GitHubManager:
    """Manager GitHub integration via planfile backend.
    
    Provides synchronization between proxym tickets and GitHub issues
    using planfile's robust GitHub backend (PyGithub).
    
    Attributes:
        backend: Planfile GitHubBackend instance
        tickets: Proxym TicketManager instance
        repo: Repository in format "owner/repo"
    """
    
    def __init__(
        self,
        repo: str,
        token: str | None = None,
        tickets: TicketManager | None = None,
    ):
        """Initialize GitHub manager.
        
        Args:
            repo: Repository in format "owner/repo" (e.g., "wronai/proxy")
            token: GitHub Personal Access Token (defaults to GITHUB_TOKEN env var)
            tickets: Optional TicketManager instance (creates new if None)
        """
        self.token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GITHUB_API_KEY")
        if not self.token:
            raise ValueError(
                "GitHub token required. Set GITHUB_TOKEN env var or pass token parameter."
            )
        
        self.repo = repo
        self._backend: GitHubBackend | None = None
        self.tickets = tickets or TicketManager()
    
    @property
    def backend(self) -> GitHubBackend:
        """Lazy initialization of GitHubBackend."""
        if self._backend is None:
            self._backend = GitHubBackend(repo=self.repo, token=self.token)
        return self._backend
    
    def validate(self) -> bool:
        """Validate GitHub connection and credentials.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Accessing repo validates the token
            _ = self.backend.repo.full_name
            return True
        except Exception as e:
            return False
    
    def sync_ticket_to_github(
        self,
        ticket_id: str,
        labels: list[str] | None = None,
        assignee: str | None = None,
    ) -> SyncResult:
        """Create or update GitHub issue from proxym ticket.
        
        Args:
            ticket_id: Proxym ticket ID
            labels: Additional GitHub labels
            assignee: GitHub username to assign
            
        Returns:
            SyncResult with issue details
        """
        try:
            # Get ticket
            ticket = self.tickets.get(ticket_id)
            if not ticket:
                return SyncResult(
                    success=False,
                    message=f"Ticket {ticket_id} not found"
                )
            
            # Prepare labels
            issue_labels = labels or []
            issue_labels.append(f"type:{ticket.type.value}")
            issue_labels.append(f"priority:{ticket.priority.value}")
            
            # Prepare body with metadata
            body = f"{ticket.task}\n\n"
            body += f"**Proxym Ticket:** {ticket.id}\n"
            body += f"**Status:** {ticket.status.value}\n"
            body += f"**Priority:** {ticket.priority.value}\n"
            body += f"**Type:** {ticket.type.value}\n"
            
            if ticket.files:
                body += f"**Files:** {', '.join(ticket.files)}\n"
            
            if ticket.comments:
                body += "\n**Comments:**\n"
                for comment in ticket.comments[-3:]:  # Last 3 comments
                    body += f"- {comment.author}: {comment.content[:100]}...\n"
            
            # Create issue
            issue_ref: TicketRef = self.backend.create_ticket(
                title=ticket.title or ticket.task[:80],
                body=body,
                labels=issue_labels,
                priority=ticket.priority.value,
                assignee=assignee,
                metadata={
                    "proxym_ticket_id": ticket.id,
                    "proxym_status": ticket.status.value,
                }
            )
            
            # Add comment to ticket about sync
            self.tickets.comment(
                ticket_id,
                "github-sync",
                f"Synced to GitHub issue #{issue_ref.id}: {issue_ref.url}"
            )
            
            return SyncResult(
                success=True,
                ticket_id=ticket_id,
                issue_number=int(issue_ref.id),
                issue_url=issue_ref.url,
                message=f"Created GitHub issue #{issue_ref.id}",
                metadata={
                    "labels": issue_labels,
                    "assignee": assignee,
                }
            )
            
        except Exception as e:
            return SyncResult(
                success=False,
                ticket_id=ticket_id,
                message=f"Sync failed: {str(e)}"
            )
    
    def sync_issue_to_ticket(
        self,
        issue_number: int,
        create_if_missing: bool = True,
    ) -> SyncResult:
        """Create or update proxym ticket from GitHub issue.
        
        Args:
            issue_number: GitHub issue number
            create_if_missing: Create new ticket if not exists
            
        Returns:
            SyncResult with ticket details
        """
        try:
            # Get issue status
            issue: TicketStatus = self.backend.get_ticket(str(issue_number))
            
            # Try to find existing ticket by GitHub reference
            ticket = None
            for t in self.tickets.list():
                for comment in t.comments:
                    if f"github issue #{issue_number}" in comment.content.lower():
                        ticket = t
                        break
                if ticket:
                    break
            
            if ticket:
                # Update existing ticket
                updates = {
                    "status": TicketStatusEnum(issue.status) if issue.status in ["open", "closed"] else TicketStatusEnum.TODO,
                }
                self.tickets.update(ticket.id, **updates)
                
                return SyncResult(
                    success=True,
                    ticket_id=ticket.id,
                    issue_number=issue_number,
                    message=f"Updated ticket {ticket.id} from issue #{issue_number}"
                )
            
            elif create_if_missing:
                # Create new ticket from issue
                # Note: We need to fetch full issue details
                # For now, create basic ticket
                new_ticket = self.tickets.create(
                    task=f"GitHub Issue #{issue_number}: {issue.status}",
                    type_="task",
                    priority="medium",
                )
                
                # Add reference comment
                self.tickets.comment(
                    new_ticket.id,
                    "github-sync",
                    f"Synced from GitHub issue #{issue_number}"
                )
                
                return SyncResult(
                    success=True,
                    ticket_id=new_ticket.id,
                    issue_number=issue_number,
                    message=f"Created ticket {new_ticket.id} from issue #{issue_number}"
                )
            
            else:
                return SyncResult(
                    success=False,
                    issue_number=issue_number,
                    message="Ticket not found and create_if_missing=False"
                )
                
        except Exception as e:
            return SyncResult(
                success=False,
                issue_number=issue_number,
                message=f"Sync failed: {str(e)}"
            )
    
    def sync_bidirectional(
        self,
        ticket_id: str | None = None,
        issue_number: int | None = None,
    ) -> SyncResult:
        """Perform bidirectional sync between ticket and issue.
        
        If only ticket_id provided -> creates/updates GitHub issue
        If only issue_number provided -> creates/updates proxym ticket
        If both provided -> syncs both ways (merge changes)
        
        Args:
            ticket_id: Proxym ticket ID
            issue_number: GitHub issue number
            
        Returns:
            SyncResult
        """
        if ticket_id and not issue_number:
            # Ticket -> GitHub
            return self.sync_ticket_to_github(ticket_id)
        
        elif issue_number and not ticket_id:
            # GitHub -> Ticket
            return self.sync_issue_to_ticket(issue_number)
        
        elif ticket_id and issue_number:
            # Bidirectional - currently just updates both
            # TODO: Implement proper merge logic
            ticket_result = self.sync_ticket_to_github(ticket_id)
            issue_result = self.sync_issue_to_ticket(issue_number, create_if_missing=False)
            
            return SyncResult(
                success=ticket_result.success and issue_result.success,
                ticket_id=ticket_id,
                issue_number=issue_number,
                issue_url=ticket_result.issue_url,
                message=f"Bidirectional sync: {ticket_result.message}; {issue_result.message}"
            )
        
        else:
            return SyncResult(
                success=False,
                message="At least one of ticket_id or issue_number must be provided"
            )
    
    def list_github_issues(
        self,
        state: str = "all",
        labels: list[str] | None = None,
        limit: int = 30,
    ) -> list[TicketStatus]:
        """List GitHub issues with optional filtering.
        
        Args:
            state: Issue state (open, closed, all)
            labels: Filter by labels
            limit: Maximum results
            
        Returns:
            List of TicketStatus objects
        """
        return self.backend.list_tickets(
            state=state,
            labels=labels,
            limit=limit
        )
    
    def update_issue_status(
        self,
        issue_number: int,
        status: str,  # "open" or "closed"
    ) -> bool:
        """Update GitHub issue status.
        
        Args:
            issue_number: Issue number
            status: New status ("open" or "closed")
            
        Returns:
            True if successful
        """
        try:
            self.backend.update_ticket(
                ticket_id=str(issue_number),
                status=status
            )
            return True
        except Exception:
            return False
    
    def search_issues(self, query: str) -> list[TicketStatus]:
        """Search GitHub issues by text.
        
        Args:
            query: Search text
            
        Returns:
            Matching issues
        """
        return self.backend.search_tickets(query)


class GitHubSyncManager:
    """High-level manager for GitHub-Proxym synchronization workflows.
    
    Manages multiple GitHub integrations and provides batch sync capabilities.
    """
    
    def __init__(self, tickets: TicketManager | None = None):
        """Initialize sync manager.
        
        Args:
            tickets: Optional TicketManager instance
        """
        self.tickets = tickets or TicketManager()
        self._github_instances: dict[str, GitHubManager] = {}
    
    def register_repo(
        self,
        name: str,
        repo: str,
        token: str | None = None,
    ) -> GitHubManager:
        """Register a GitHub repository for syncing.
        
        Args:
            name: Reference name for this repo
            repo: Repository in format "owner/repo"
            token: GitHub token (defaults to env var)
            
        Returns:
            GitHubManager instance
        """
        gh = GitHubManager(repo=repo, token=token, tickets=self.tickets)
        self._github_instances[name] = gh
        return gh
    
    def get_repo(self, name: str) -> GitHubManager | None:
        """Get registered GitHub manager by name."""
        return self._github_instances.get(name)
    
    def sync_all_pending_tickets(
        self,
        repo_name: str,
        status_filter: str = "in_progress",
    ) -> list[SyncResult]:
        """Sync all tickets matching status to GitHub.
        
        Args:
            repo_name: Registered repository name
            status_filter: Only sync tickets with this status
            
        Returns:
            List of SyncResults
        """
        gh = self.get_repo(repo_name)
        if not gh:
            raise ValueError(f"Repository '{repo_name}' not registered")
        
        tickets = self.tickets.list(status=status_filter)
        results = []
        
        for ticket in tickets:
            result = gh.sync_ticket_to_github(ticket.id)
            results.append(result)
        
        return results
    
    def sync_issues_to_tickets(
        self,
        repo_name: str,
        state: str = "open",
        limit: int = 10,
    ) -> list[SyncResult]:
        """Import GitHub issues as proxym tickets.
        
        Args:
            repo_name: Registered repository name
            state: Issue state to import
            limit: Maximum issues to import
            
        Returns:
            List of SyncResults
        """
        gh = self.get_repo(repo_name)
        if not gh:
            raise ValueError(f"Repository '{repo_name}' not registered")
        
        issues = gh.list_github_issues(state=state, limit=limit)
        results = []
        
        for issue in issues:
            result = gh.sync_issue_to_ticket(int(issue.id))
            results.append(result)
        
        return results
