"""Strategy execution integration via planfile executor.

This module provides wrappers around planfile's StrategyExecutor,
enabling direct execution of planfile strategy.yaml files in proxym.

Przykład:
    >>> from proxym.lib import StrategyRunner, TicketManager
    >>> 
    >>> # Wykonanie strategii
    >>> runner = StrategyRunner()
    >>> results = runner.execute("strategy.yaml", project_path="./my-project")
    >>> 
    >>> # Import strategii jako ticket-y
    >>> from proxym.lib import StrategyImporter
    >>> importer = StrategyImporter(tickets=TicketManager())
    >>> importer.import_strategy("strategy.yaml", create_tickets=True)
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from proxym.lib._tickets import TicketManager


@dataclass
class StrategyTaskResult:
    """Result of executing a strategy task."""
    task_name: str
    status: str  # success, failed, skipped, dry_run
    model_used: str
    response: str = ""
    error: str | None = None
    execution_time: float = 0.0
    ticket_id: str | None = None


@dataclass
class SprintResult:
    """Result of executing a sprint."""
    sprint_id: int
    sprint_name: str
    tasks: list[StrategyTaskResult] = field(default_factory=list)
    status: str = "pending"  # pending, running, completed, failed


@dataclass
class StrategyExecutionResult:
    """Complete result of strategy execution."""
    strategy_name: str
    strategy_file: str
    sprints: list[SprintResult] = field(default_factory=list)
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    dry_run: bool = False
    execution_time: float = 0.0


class StrategyRunner:
    """Execute planfile strategies with proxym integration.
    
    Wraps planfile's StrategyExecutor and CIRunner to provide
    unified strategy execution with ticket creation.
    
    Attributes:
        project_path: Path to project
        config: Execution configuration
    """
    
    def __init__(
        self,
        project_path: str = ".",
        config: dict[str, Any] | None = None,
    ):
        """Initialize strategy runner.
        
        Args:
            project_path: Path to project
            config: Optional configuration overrides
        """
        self.project_path = Path(project_path)
        self.config = config or {}
        
        # Try to load planfile executors
        self._executor = None
        self._ci_runner = None
        
        try:
            from planfile.executor_standalone import StrategyExecutor, LLMClient
            self._StrategyExecutor = StrategyExecutor
            self._LLMClient = LLMClient
        except Exception:
            self._StrategyExecutor = None
            self._LLMClient = None
        
        try:
            from planfile.ci import CIRunner
            self._CIRunner = CIRunner
        except Exception:
            self._CIRunner = None
    
    def is_available(self) -> bool:
        """Check if strategy execution is available."""
        return self._StrategyExecutor is not None
    
    def load_strategy(self, strategy_path: str | Path) -> dict[str, Any]:
        """Load and validate strategy file.
        
        Args:
            strategy_path: Path to strategy.yaml
            
        Returns:
            Strategy dict with name, sprints, tasks
        """
        path = Path(strategy_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Strategy file not found: {path}")
        
        # Try planfile loader
        try:
            from planfile.runner import load_valid_strategy
            strategy = load_valid_strategy(str(path))
            return {
                "name": strategy.name if hasattr(strategy, 'name') else "Unknown",
                "sprints": self._convert_sprints(strategy),
                "goal": strategy.goal if hasattr(strategy, 'goal') else None,
            }
        except Exception:
            pass
        
        # Fallback: load YAML directly
        import yaml
        with open(path) as f:
            data = yaml.safe_load(f)
        
        return {
            "name": data.get("name", "Unknown Strategy"),
            "sprints": data.get("sprints", []),
            "goal": data.get("goal", {}),
        }
    
    def _convert_sprints(self, strategy) -> list[dict]:
        """Convert planfile sprints to dicts."""
        sprints = []
        if hasattr(strategy, 'sprints'):
            for sprint in strategy.sprints:
                tasks = []
                if hasattr(sprint, 'tasks'):
                    for task in sprint.tasks:
                        tasks.append({
                            "name": task.name if hasattr(task, 'name') else "Unknown",
                            "type": task.type if hasattr(task, 'type') else "task",
                            "description": task.description if hasattr(task, 'description') else "",
                            "priority": task.priority if hasattr(task, 'priority') else "medium",
                        })
                sprints.append({
                    "id": sprint.id if hasattr(sprint, 'id') else len(sprints) + 1,
                    "name": sprint.name if hasattr(sprint, 'name') else f"Sprint {len(sprints) + 1}",
                    "tasks": tasks,
                })
        return sprints
    
    def execute(
        self,
        strategy_path: str | Path,
        dry_run: bool = False,
        sprint_filter: int | None = None,
        model_override: str | None = None,
        on_progress: Callable[[str], None] | None = None,
    ) -> StrategyExecutionResult:
        """Execute strategy file.
        
        Runs all tasks in strategy using planfile's executor
        with proxym's LLM client.
        
        Args:
            strategy_path: Path to strategy.yaml
            dry_run: Simulate without executing
            sprint_filter: Execute only specific sprint
            model_override: Override model selection
            on_progress: Progress callback (message)
            
        Returns:
            StrategyExecutionResult with all task results
        """
        import time
        start_time = time.time()
        
        # Load strategy
        strategy_info = self.load_strategy(strategy_path)
        
        result = StrategyExecutionResult(
            strategy_name=strategy_info["name"],
            strategy_file=str(strategy_path),
            dry_run=dry_run,
        )
        
        # Use planfile executor if available
        if self._StrategyExecutor:
            try:
                # Create proxym-backed LLM client
                def client_func(messages, model):
                    from proxym.lib._llm import LLMClient
                    llm = LLMClient()
                    prompt = messages[0].get("content", "") if messages else ""
                    return llm.chat(prompt, model=model)
                
                client = self._LLMClient(client_func, self.config)
                executor = self._StrategyExecutor(client, self.config)
                
                # Execute
                pf_results = executor.execute_strategy(
                    strategy=strategy_path,
                    project_path=str(self.project_path),
                    dry_run=dry_run,
                    sprint_filter=sprint_filter,
                    model_override=model_override,
                    on_progress=on_progress,
                )
                
                # Convert results
                for pf_result in pf_results:
                    task_result = StrategyTaskResult(
                        task_name=pf_result.task_name,
                        status=pf_result.status,
                        model_used=pf_result.model_used,
                        response=pf_result.response if hasattr(pf_result, 'response') else "",
                        error=pf_result.error if hasattr(pf_result, 'error') else None,
                        execution_time=pf_result.execution_time if hasattr(pf_result, 'execution_time') else 0.0,
                    )
                    
                    # Add to sprint structure
                    sprint_id = 1  # Default
                    existing = [s for s in result.sprints if s.sprint_id == sprint_id]
                    if existing:
                        existing[0].tasks.append(task_result)
                    else:
                        result.sprints.append(SprintResult(
                            sprint_id=sprint_id,
                            sprint_name="Default Sprint",
                            tasks=[task_result],
                        ))
                    
                    # Update counters
                    result.total_tasks += 1
                    if task_result.status == "success":
                        result.completed_tasks += 1
                    elif task_result.status == "failed":
                        result.failed_tasks += 1
                
            except Exception as e:
                # Add error as failed task
                result.sprints.append(SprintResult(
                    sprint_id=0,
                    sprint_name="Error",
                    tasks=[StrategyTaskResult(
                        task_name="Strategy execution",
                        status="failed",
                        model_used="none",
                        error=str(e),
                    )],
                    status="failed",
                ))
                result.failed_tasks += 1
        
        else:
            # Fallback: mock execution
            if on_progress:
                on_progress("Planfile executor not available, using mock execution")
            
            for sprint in strategy_info.get("sprints", []):
                sprint_result = SprintResult(
                    sprint_id=sprint.get("id", 1),
                    sprint_name=sprint.get("name", "Unknown"),
                )
                
                for task in sprint.get("tasks", []):
                    task_result = StrategyTaskResult(
                        task_name=task.get("name", "Unknown"),
                        status="dry_run" if dry_run else "mock",
                        model_used=model_override or "balanced",
                        response=f"Mock execution of: {task.get('description', '')}",
                    )
                    sprint_result.tasks.append(task_result)
                    result.total_tasks += 1
                    if dry_run:
                        result.completed_tasks += 1
                
                result.sprints.append(sprint_result)
        
        result.execution_time = time.time() - start_time
        return result
    
    def run_with_ci(
        self,
        strategy_path: str | Path,
        max_iterations: int = 5,
        auto_fix: bool = True,
    ) -> dict[str, Any]:
        """Run strategy with CI loop.
        
        Executes strategy and runs CI loop for verification.
        
        Args:
            strategy_path: Path to strategy.yaml
            max_iterations: Max CI iterations
            auto_fix: Attempt auto-fix of failures
            
        Returns:
            Combined CI and strategy results
        """
        if not self._CIRunner:
            return {
                "error": "CIRunner not available",
                "strategy_result": None,
                "ci_result": None,
            }
        
        try:
            # Initialize CI runner with strategy
            ci = self._CIRunner(
                strategy_path=str(strategy_path),
                project_path=str(self.project_path),
                max_iterations=max_iterations,
                auto_fix=auto_fix,
            )
            
            # Run CI loop
            ci_results = ci.run_loop()
            
            # Execute strategy if CI passes
            strategy_result = None
            if ci_results.get("success"):
                strategy_result = self.execute(
                    strategy_path,
                    dry_run=False,
                )
            
            return {
                "ci_result": ci_results,
                "strategy_result": strategy_result,
                "combined_success": ci_results.get("success") and strategy_result is not None,
            }
            
        except Exception as e:
            return {
                "error": str(e),
                "strategy_result": None,
                "ci_result": None,
            }


class StrategyImporter:
    """Import planfile strategy as proxym tickets.
    
    Converts planfile strategy.yaml into proxym tickets and sprints,
    enabling strategy tracking in proxym dashboard.
    
    Attributes:
        tickets: TicketManager instance
        project_name: Target project name
    """
    
    def __init__(
        self,
        tickets: TicketManager | None = None,
        project_name: str = "planfile-import",
    ):
        """Initialize strategy importer.
        
        Args:
            tickets: TicketManager instance
            project_name: Project name for imported tickets
        """
        self.tickets = tickets or TicketManager()
        self.project_name = project_name
        
        # Use existing proxym.planfile if available
        self._existing_importer = None
        try:
            from proxym.planfile.importer import import_strategy
            self._existing_importer = import_strategy
        except Exception:
            pass
    
    def import_strategy(
        self,
        strategy_path: str | Path,
        create_tickets: bool = True,
        create_sprints: bool = True,
        backend: str = "local",
    ) -> dict[str, Any]:
        """Import strategy as tickets and sprints.
        
        Uses existing proxym.planfile.importer if available,
        otherwise implements custom import logic.
        
        Args:
            strategy_path: Path to strategy.yaml
            create_tickets: Create tickets from tasks
            create_sprints: Create sprints from strategy sprints
            backend: Ticket backend (local/github/etc)
            
        Returns:
            Import results with created ticket/sprint IDs
        """
        # Try existing importer first
        if self._existing_importer:
            try:
                return self._existing_importer(
                    strategy_path=strategy_path,
                    project_name=self.project_name,
                    backend=backend,
                    dry_run=not create_tickets,
                )
            except Exception:
                pass
        
        # Custom import logic
        results = {
            "tickets_created": 0,
            "sprints_created": 0,
            "ticket_ids": [],
            "sprint_ids": [],
            "strategy_name": None,
        }
        
        # Load strategy
        runner = StrategyRunner()
        strategy = runner.load_strategy(strategy_path)
        
        results["strategy_name"] = strategy["name"]
        
        # Import sprints
        if create_sprints and strategy.get("sprints"):
            for sprint_data in strategy["sprints"]:
                sprint_id = self._create_sprint(sprint_data)
                if sprint_id:
                    results["sprints_created"] += 1
                    results["sprint_ids"].append(sprint_id)
        
        # Import tasks as tickets
        if create_tickets:
            for sprint_data in strategy.get("sprints", []):
                for task in sprint_data.get("tasks", []):
                    ticket_id = self._create_ticket_from_task(task, sprint_data)
                    if ticket_id:
                        results["tickets_created"] += 1
                        results["ticket_ids"].append(ticket_id)
        
        return results
    
    def _create_sprint(self, sprint_data: dict) -> str | None:
        """Create sprint from strategy sprint data."""
        # Note: proxym doesn't have explicit sprints yet,
        # so we create a milestone ticket
        try:
            sprint_name = sprint_data.get("name", "Unknown Sprint")
            ticket = self.tickets.create(
                task=f"Sprint: {sprint_name}",
                type_="milestone",
                priority="high",
                title=sprint_name,
            )
            return ticket.id
        except Exception:
            return None
    
    def _create_ticket_from_task(
        self,
        task: dict,
        sprint: dict,
    ) -> str | None:
        """Create ticket from strategy task."""
        try:
            task_type = task.get("type", "task")
            type_map = {
                "feature": "feature",
                "tech_debt": "tech_debt",
                "bug": "bug",
                "chore": "task",
                "documentation": "task",
            }
            
            ticket = self.tickets.create(
                task=task.get("description", task.get("name", "Unknown task")),
                type_=type_map.get(task_type, "task"),
                priority=task.get("priority", "medium"),
                title=task.get("name", "Unknown task"),
            )
            
            # Add metadata as comment
            self.tickets.comment(
                ticket.id,
                "planfile-import",
                f"Imported from strategy: {task.get('name')}\n"
                f"Type: {task_type}\n"
                f"Sprint: {sprint.get('name')}",
            )
            
            return ticket.id
            
        except Exception:
            return None
    
    def sync_strategy_status(
        self,
        strategy_path: str | Path,
    ) -> dict[str, Any]:
        """Sync strategy execution status with tickets.
        
        Updates proxym ticket statuses based on strategy execution results.
        
        Args:
            strategy_path: Path to strategy.yaml
            
        Returns:
            Sync results
        """
        # Load strategy
        runner = StrategyRunner()
        strategy = runner.load_strategy(strategy_path)
        
        results = {
            "tickets_updated": 0,
            "status_map": {},
        }
        
        # Find all planfile-related tickets
        all_tickets = self.tickets.list()
        
        for ticket in all_tickets:
            # Check if this is a planfile-imported ticket
            is_planfile = False
            source_sprint = None
            
            for comment in ticket.comments:
                if "planfile-import" in comment.author or "planfile" in comment.content.lower():
                    is_planfile = True
                    # Try to extract sprint info
                    if "Sprint:" in comment.content:
                        parts = comment.content.split("Sprint:")
                        if len(parts) > 1:
                            source_sprint = parts[1].strip().split("\n")[0]
                    break
            
            if is_planfile:
                # Check if corresponding sprint/task is complete
                # (This would need execution results)
                results["status_map"][ticket.id] = ticket.status
        
        return results
