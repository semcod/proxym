"""AI Proxy — Intelligent multi-provider LLM gateway with semantic caching and delta context."""

__version__ = "0.1.125"

# Library API - użycie bezpośrednie bez serwera HTTP
from proxym.lib import (
    JobManager,
    LLMClient,
    TicketManager,
    ToolRunner,
)

__all__ = [
    "TicketManager",
    "ToolRunner",
    "LLMClient",
    "JobManager",
]
