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
"""

from __future__ import annotations

from proxym.lib._tickets import TicketManager
from proxym.lib._tools import ToolRunner
from proxym.lib._llm import LLMClient
from proxym.lib._jobs import JobManager

__all__ = [
    "TicketManager",
    "ToolRunner", 
    "LLMClient",
    "JobManager",
]

__version__ = "0.1.0"
