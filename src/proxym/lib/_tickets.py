"""Ticket management bezpośrednio przez bibliotekę."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from proxym.config import get_settings
from proxym.dashboard.tickets import (
    TicketManager as _TicketManager,
    Ticket,
    TicketStatus,
    TicketPriority,
    TicketType,
)
from proxym.storage import DEFAULT_SQLITE_PATH


class TicketManager:
    """Manager ticketów bezpośrednio bez serwera HTTP.
    
    Przykład:
        >>> mgr = TicketManager()
        >>> ticket = mgr.create("Naprawić bug", type_="bug", priority="high")
        >>> print(ticket.id)
        >>> mgr.comment(ticket.id, "aider", "Naprawione!")
    """
    
    def __init__(self, persist_path: str | None = None):
        """Inicjalizacja managera.
        
        Args:
            persist_path: Ścieżka do SQLite (domyślnie ~/.local/share/proxym/proxym.sqlite)
        """
        from pathlib import Path
        path = Path(persist_path or DEFAULT_SQLITE_PATH)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._mgr = _TicketManager(persist_path=path)
    
    def create(
        self,
        task: str,
        type_: str = "task",
        priority: str = "medium",
        title: str | None = None,
        files: list[str] | None = None,
    ) -> Ticket:
        """Utwórz nowy ticket.
        
        Args:
            task: Opis zadania
            type_: Typ (task, bug, feature, research, docs)
            priority: Priorytet (low, medium, high, critical)
            title: Opcjonalny tytuł (domyślnie pierwsze 50 znaków task)
            files: Lista plików do zmiany
            
        Returns:
            Utworzony ticket
        """
        from proxym.dashboard.tickets._models import Ticket, TicketType, TicketPriority
        
        ticket = Ticket(
            task=task,
            type=TicketType(type_),
            priority=TicketPriority(priority),
            title=title or "",
            files=files or [],
        )
        return self._mgr.create_ticket(ticket)
    
    def get(self, ticket_id: str) -> Ticket | None:
        """Pobierz ticket po ID."""
        return self._mgr.get_ticket(ticket_id)
    
    def list(
        self,
        status: str | None = None,
        priority: str | None = None,
        tool: str | None = None,
    ) -> list[Ticket]:
        """Lista ticketów z opcjonalnym filtrowaniem."""
        tickets = self._mgr.list_tickets()
        
        if status:
            tickets = [t for t in tickets if t.status.value == status]
        if priority:
            tickets = [t for t in tickets if t.priority.value == priority]
        if tool:
            tickets = [t for t in tickets if t.assigned_tool and t.assigned_tool.tool == tool]
            
        return tickets
    
    def update(self, ticket_id: str, **updates: Any) -> Ticket | None:
        """Zaktualizuj ticket.
        
        Args:
            ticket_id: ID ticketu
            **updates: Pola do aktualizacji (status, priority, task, itp.)
        """
        # Konwersja statusu jeśli potrzebna
        if "status" in updates and isinstance(updates["status"], str):
            updates["status"] = TicketStatus(updates["status"])
        if "priority" in updates and isinstance(updates["priority"], str):
            updates["priority"] = TicketPriority(updates["priority"])
            
        return self._mgr.update_ticket(ticket_id, updates)
    
    def comment(self, ticket_id: str, author: str, content: str) -> Ticket | None:
        """Dodaj komentarz do ticketu.
        
        Args:
            ticket_id: ID ticketu
            author: Autor komentarza (np. "aider", "user", "orchestrator")
            content: Treść komentarza
        """
        from proxym.dashboard.tickets._models import TicketComment
        
        comment = TicketComment(author=author, content=content)
        if self._mgr.add_comment(ticket_id, comment):
            return self._mgr.get_ticket(ticket_id)
        return None
    
    def assign_tool(self, ticket_id: str, tool: str, **kwargs) -> Ticket | None:
        """Przypisz tool do ticketu.
        
        Args:
            ticket_id: ID ticketu
            tool: Nazwa toola (aider, claude-code, human, itp.)
            **kwargs: Dodatkowe opcje (agent_mode, model, instance)
        """
        from proxym.dashboard.tickets import ToolAssignment
        
        assignment = ToolAssignment(
            tool=tool,
            agent_mode=kwargs.get("agent_mode", ""),
            model=kwargs.get("model", ""),
            instance=kwargs.get("instance", ""),
        )
        return self._mgr.assign_tool(ticket_id, assignment)
    
    def delete(self, ticket_id: str) -> bool:
        """Usuń ticket."""
        return self._mgr.delete_ticket(ticket_id)
