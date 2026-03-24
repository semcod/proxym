"""Domain queries — read-only request objects."""

from proxym.domain.queries.project_queries import (
    ListProjectsQuery,
    GetProjectQuery,
    GetProjectTicketsQuery,
)
from proxym.domain.queries.setup_queries import GetSetupChecklistQuery

__all__ = [
    "ListProjectsQuery",
    "GetProjectQuery",
    "GetProjectTicketsQuery",
    "GetSetupChecklistQuery",
]
