"""AI Proxy — Intelligent multi-provider LLM gateway with semantic caching and delta context."""

__version__ = "0.1.123"

# Library API - użycie bezpośrednie bez serwera HTTP
from proxym.lib import (
    TicketManager,
    ToolRunner,
    LLMClient,
    JobManager,
)

__all__ = [
    "TicketManager",
    "ToolRunner",
    "LLMClient",
    "JobManager",
]
