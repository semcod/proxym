"""Tool runner bezpośrednio przez bibliotekę."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from proxym.tools import ToolRegistry
from proxym.tools.executor import ToolExecutor
from proxym.config import get_settings


class ToolRunner:
    """Uruchamianie toolów bezpośrednio bez serwera HTTP.
    
    Przykład:
        >>> runner = ToolRunner()
        >>> result = runner.run("aider", "Napisz funkcję hello()")
        >>> print(result.output)
        
        >>> # Async
        >>> result = await runner.run_async("aider", "Task", wait=True)
    """
    
    def __init__(self):
        """Inicjalizacja runnera."""
        self._registry = ToolRegistry.get()
        self._executor: ToolExecutor | None = None
    
    def _get_executor(self) -> ToolExecutor:
        """Lazily initialize executor."""
        if self._executor is None:
            self._executor = ToolExecutor()
            # Uruchom tylko jeśli nie jest już uruchomiony
            if not hasattr(self._executor, '_started') or not self._executor._started:
                asyncio.run(self._executor.start())
                self._executor._started = True
        return self._executor
    
    def list_tools(self) -> list[dict[str, Any]]:
        """Lista dostępnych tooli."""
        tools = self._registry.list_tools()
        return [
            {
                "name": t.name,
                "available": t.is_available,
                "default_model": t.default_model,
                "description": t.description,
            }
            for t in tools
        ]
    
    def run(
        self,
        tool: str,
        prompt: str,
        project_dir: str | None = None,
        files: list[str] | None = None,
        model: str | None = None,
        wait: bool = True,
        timeout: int = 300,
    ) -> dict[str, Any]:
        """Uruchom tool synchronicznie.
        
        Args:
            tool: Nazwa toola (aider, claude-code, codex, itp.)
            prompt: Prompt/zadanie dla toola
            project_dir: Katalog projektu (domyślnie aktualny)
            files: Lista plików do zmiany
            model: Model do użycia (domyślnie z konfiguracji toola)
            wait: Czy czekać na zakończenie
            timeout: Timeout w sekundach
            
        Returns:
            Wynik wykonania jako dict
        """
        return asyncio.run(self.run_async(
            tool=tool,
            prompt=prompt,
            project_dir=project_dir,
            files=files,
            model=model,
            wait=wait,
            timeout=timeout,
        ))
    
    async def run_async(
        self,
        tool: str,
        prompt: str,
        project_dir: str | None = None,
        files: list[str] | None = None,
        model: str | None = None,
        wait: bool = True,
        timeout: int = 300,
    ) -> dict[str, Any]:
        """Uruchom tool asynchronicznie.
        
        Args:
            tool: Nazwa toola
            prompt: Prompt dla toola
            project_dir: Katalog projektu
            files: Lista plików
            model: Model do użycia
            wait: Czy czekać na zakończenie
            timeout: Timeout
            
        Returns:
            Wynik jako dict z polami: output, error, status, duration
        """
        executor = self._get_executor()
        tool_def = self._registry.get_tool(tool)
        
        if not tool_def:
            return {
                "status": "error",
                "error": f"Tool '{tool}' not found",
                "output": "",
                "duration": 0,
            }
        
        # Przygotuj environment
        env_snapshot = None
        if tool_def.requires_project_dir:
            resolved_dir = Path(project_dir or ".").resolve()
            env_snapshot = {"project_dir": str(resolved_dir)}
        
        # Stwórz job
        job = await executor.enqueue(
            tool=tool,
            prompt=prompt,
            files=files or [],
            model=model or tool_def.default_model,
            env_snapshot=env_snapshot,
        )
        
        if not wait:
            return {
                "job_id": job.id,
                "status": job.status.value,
                "output": "",
                "duration": 0,
            }
        
        # Czekaj na zakończenie
        try:
            finished_job = await asyncio.wait_for(
                executor.wait_for_job(job.id),
                timeout=timeout,
            )
            
            return {
                "job_id": finished_job.id,
                "status": finished_job.status.value,
                "output": finished_job.result.output if finished_job.result else "",
                "error": finished_job.result.error if finished_job.result else None,
                "duration": finished_job.finished_at - finished_job.started_at if finished_job.finished_at else 0,
                "execution_metadata": finished_job.result.execution_metadata if finished_job.result else None,
            }
        except asyncio.TimeoutError:
            return {
                "job_id": job.id,
                "status": "timeout",
                "output": "",
                "error": f"Timeout after {timeout}s",
                "duration": timeout,
            }
