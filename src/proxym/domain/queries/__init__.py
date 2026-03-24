"""Domain queries — read-only request objects."""

from proxym.domain.queries.project_queries import (
    ListProjectsQuery,
    GetProjectQuery,
    GetProjectTicketsQuery,
)

__all__ = [
    "ListProjectsQuery",
    "GetProjectQuery",
    "GetProjectTicketsQuery",
]
