"""Job management bezpośrednio przez bibliotekę."""

from __future__ import annotations

import asyncio
from typing import Any

from proxym.tools.executor import ToolExecutor
from proxym.domain.setup import get_event_store


class JobManager:
    """Menedżer jobów bezpośrednio bez serwera HTTP.
    
    Przykład:
        >>> jobs = JobManager()
        >>> # Lista jobów
        >>> for job in jobs.list(status="running"):
        ...     print(job.id, job.tool, job.status)
        >>>
        >>> # Pobierz konkretny job
        >>> job = jobs.get("job-id")
        >>> print(job.result.output)
    """
    
    def __init__(self):
        """Inicjalizacja menedżera jobów."""
        self._executor: ToolExecutor | None = None
    
    def _get_executor(self) -> ToolExecutor:
        """Lazily initialize executor."""
        if self._executor is None:
            self._executor = ToolExecutor()
        return self._executor
    
    def list(
        self,
        status: str | None = None,
        tool: str | None = None,
        ticket_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Lista jobów z opcjonalnym filtrowaniem.
        
        Args:
            status: Filtrowanie po statusie (queued, running, done, failed)
            tool: Filtrowanie po toolu (aider, claude-code, itp.)
            ticket_id: Filtrowanie po ticket ID
            limit: Limit wyników
            
        Returns:
            Lista jobów jako dict
        """
        executor = self._get_executor()
        jobs = executor.list_jobs(limit=limit)
        
        result = []
        for job in jobs:
            # Filtrowanie
            if status and job.status.value != status:
                continue
            if tool and job.tool != tool:
                continue
            if ticket_id and job.ticket_id != ticket_id:
                continue
            
            result.append(self._job_to_dict(job))
        
        return result
    
    def get(self, job_id: str) -> dict[str, Any] | None:
        """Pobierz szczegóły jobu po ID.
        
        Args:
            job_id: ID jobu
            
        Returns:
            Dict z danymi jobu lub None jeśli nie znaleziono
        """
        executor = self._get_executor()
        job = executor.get_job(job_id)
        
        if not job:
            return None
        
        return self._job_to_dict(job)
    
    def cancel(self, job_id: str) -> bool:
        """Anuluj job.
        
        Args:
            job_id: ID jobu do anulowania
            
        Returns:
            True jeśli anulowano, False jeśli nie znaleziono lub już zakończony
        """
        executor = self._get_executor()
        job = executor.get_job(job_id)
        
        if not job or job.status.value in ("done", "failed", "cancelled"):
            return False
        
        asyncio.run(executor.cancel_job(job_id))
        return True
    
    def wait(self, job_id: str, timeout: float | None = None) -> dict[str, Any] | None:
        """Czekaj na zakończenie jobu.
        
        Args:
            job_id: ID jobu
            timeout: Timeout w sekundach (None = czekaj w nieskończoność)
            
        Returns:
            Dict z wynikiem jobu lub None jeśli timeout
        """
        executor = self._get_executor()
        
        try:
            job = asyncio.run(
                asyncio.wait_for(
                    executor.wait_for_job(job_id),
                    timeout=timeout,
                )
            )
            return self._job_to_dict(job)
        except asyncio.TimeoutError:
            return None
    
    def events(self, since: float | None = None, limit: int = 100) -> list[dict[str, Any]]:
        """Pobierz eventy związane z jobami.
        
        Args:
            since: Timestamp od którego pobierać (epoch)
            limit: Limit wyników
            
        Returns:
            Lista eventów
        """
        event_store = get_event_store()
        events = event_store.all_events(since=since, limit=limit)
        
        job_events = []
        for event in events:
            if event.event_type in ("JobCompleted", "JobFailed", "JobCancelled", "JobEnqueued"):
                job_events.append({
                    "id": event.event_id,
                    "type": event.event_type,
                    "timestamp": event.timestamp,
                    "aggregate_id": event.aggregate_id,
                    "data": event.data,
                })
        
        return job_events
    
    def _job_to_dict(self, job) -> dict[str, Any]:
        """Konwertuj job na dict."""
        result = {
            "id": job.id,
            "tool": job.tool,
            "status": job.status.value,
            "prompt": job.prompt[:200] + "..." if len(job.prompt) > 200 else job.prompt,
            "ticket_id": job.ticket_id,
            "created_at": job.created_at,
            "started_at": job.started_at,
            "finished_at": job.finished_at,
        }
        
        if job.result:
            result["output"] = job.result.output
            result["error"] = job.result.error
            result["execution_metadata"] = job.result.execution_metadata
        
        return result
