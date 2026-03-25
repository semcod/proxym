"""API integration tests for Tickets & Sprints endpoints.

Tests the full HTTP API surface for ticket/sprint management:
  - CRUD via /dashboard/tickets and /dashboard/sprints
  - Tool assignment via /dashboard/tickets/{id}/assign
  - Comments via /dashboard/tickets/{id}/comment
  - Board view via /dashboard/tickets/board/view
  - Sprint stats via /dashboard/sprints/{id}
  - Filtering by status, priority, tool, tag, sprint
"""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from proxym.tools.adapters import ToolResult
from proxym.tools.executor import JobStatus, ToolExecutor, ToolJob

with patch.dict("os.environ", {
    "AI_PROXY_MASTER_KEY": "sk-test-tickets",
    "ANTHROPIC_API_KEY": "sk-ant-test",
    "REDIS_URL": "redis://localhost:6379/0",
}):
    from proxym.main import app

AUTH = {"Authorization": "Bearer sk-test-tickets"}


@pytest.fixture(autouse=True)
def _reset_ticket_state():
    """Reset ticket manager and tool executor between tests."""
    import proxym.dashboard._tickets_api as tickets_mod
    from proxym.dashboard.tickets import TicketManager
    from proxym.tools.executor import ToolExecutor
    tickets_mod._ticket_mgr = TicketManager()  # in-memory, no persistence
    ToolExecutor._instance = None  # Reset executor to prevent job execution
    yield
    tickets_mod._ticket_mgr = None
    ToolExecutor._instance = None


@pytest.fixture
def client():
    return TestClient(app)


# ── Ticket CRUD via API ──────────────────────────────────────

class TestTicketAPI:
    def test_list_tickets_empty(self, client):
        r = client.get("/dashboard/tickets")
        assert r.status_code == 200
        assert r.json()["tickets"] == []

    def test_create_ticket(self, client):
        r = client.post("/dashboard/tickets", json={
            "title": "Fix auth bug",
            "description": "OAuth redirect broken",
            "priority": "high",
            "type": "bug",
            "tags": ["auth", "urgent"],
            "files": ["src/auth/login.py"],
            "estimated_hours": 2.0,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["title"] == "Fix auth bug"
        assert data["priority"] == "high"
        assert data["type"] == "bug"
        assert data["tags"] == ["auth", "urgent"]
        assert data["id"].startswith("TKT-")

    @patch("proxym.dashboard._tickets_api.ToolExecutor.get")
    def test_create_ticket_with_human_tool_skips_executor(self, mock_executor_get, client):
        r = client.post("/dashboard/tickets", json={
            "title": "Need API token",
            "description": "Collect the API token from the human owner",
            "tool": "human",
        })
        assert r.status_code == 200
        data = r.json()
        assert data["assigned_tool"]["tool"] == "human"
        assert data["status"] == "in_progress"
        assert data["last_job"] is None
        mock_executor_get.assert_not_called()

    def test_get_ticket(self, client):
        create_r = client.post("/dashboard/tickets", json={"title": "Test"})
        ticket_id = create_r.json()["id"]

        r = client.get(f"/dashboard/tickets/{ticket_id}")
        assert r.status_code == 200
        assert r.json()["title"] == "Test"
        assert "comments" in r.json()

    @patch("proxym.dashboard._tickets_api.ToolExecutor.get")
    def test_get_ticket_includes_job_history(self, mock_executor_get, client):
        create_r = client.post("/dashboard/tickets", json={"title": "History test"})
        ticket_id = create_r.json()["id"]

        older_job = ToolJob(
            ticket_id=ticket_id,
            tool_name="roo-code",
            mode="code",
            model="gemini/gemini-3-flash-preview",
            project_dir="/projects/history-old",
            prompt="Refactor the history view and update tests.",
        )
        older_job.status = JobStatus.DONE
        older_job.started_at = 100.0
        older_job.finished_at = 120.0
        older_job.result = ToolResult(
            tool="roo-code",
            ticket_id=ticket_id,
            exit_code=0,
            stdout="step 1\nstep 2",
            stderr="",
            duration_s=20.0,
            files_changed=["src/app.py"],
            execution_metadata={"adapter": "shell", "binary": "roo-code"},
        )

        newer_job = ToolJob(
            ticket_id=ticket_id,
            tool_name="claude-code",
            mode="architect",
            model="claude-opus-4-6",
            project_dir="/projects/history-new",
            prompt="Improve the ticket transparency view and expose execution metadata.",
        )
        newer_job.status = JobStatus.DONE
        newer_job.started_at = 130.0
        newer_job.finished_at = 150.0
        newer_job.result = ToolResult(
            tool="claude-code",
            ticket_id=ticket_id,
            exit_code=0,
            stdout="step 3\nstep 4",
            stderr="",
            duration_s=20.0,
            files_changed=["src/service.py"],
            execution_metadata={"adapter": "llm_fallback", "model": "claude-opus-4-6"},
        )

        executor = MagicMock()
        executor.get_jobs_for_ticket.return_value = [newer_job, older_job]
        mock_executor_get.return_value = executor

        r = client.get(f"/dashboard/tickets/{ticket_id}")
        assert r.status_code == 200
        data = r.json()
        assert len(data["job_history"]) == 2
        assert data["job_history"][0]["id"] == newer_job.id
        assert data["job_history"][0]["project_dir"] == "/projects/history-new"
        assert data["job_history"][0]["prompt_excerpt"].startswith("Improve the ticket transparency")
        assert data["job_history"][0]["result"]["stdout"] == "step 3\nstep 4"
        assert data["job_history"][0]["result"]["files_changed"] == ["src/service.py"]
        assert data["job_history"][0]["result"]["execution"]["adapter"] == "llm_fallback"
        assert data["job_history"][1]["id"] == older_job.id
        assert data["job_history"][1]["project_dir"] == "/projects/history-old"
        assert data["job_history"][1]["result"]["stdout"] == "step 1\nstep 2"
        assert data["job_history"][1]["result"]["files_changed"] == ["src/app.py"]
        assert data["job_history"][1]["result"]["execution"]["adapter"] == "shell"

    def test_get_ticket_not_found(self, client):
        r = client.get("/dashboard/tickets/TKT-FAKE00")
        assert r.status_code == 404

    def test_update_ticket(self, client):
        create_r = client.post("/dashboard/tickets", json={"title": "Original"})
        ticket_id = create_r.json()["id"]

        r = client.put(f"/dashboard/tickets/{ticket_id}", json={
            "title": "Updated",
            "status": "in_progress",
            "priority": "critical",
        })
        assert r.status_code == 200
        assert r.json()["title"] == "Updated"
        assert r.json()["status"] == "in_progress"
        assert r.json()["priority"] == "critical"

    def test_update_ticket_not_found(self, client):
        r = client.put("/dashboard/tickets/TKT-FAKE00", json={"title": "X"})
        assert r.status_code == 404

    def test_delete_ticket(self, client):
        create_r = client.post("/dashboard/tickets", json={"title": "Delete me"})
        ticket_id = create_r.json()["id"]

        r = client.delete(f"/dashboard/tickets/{ticket_id}")
        assert r.status_code == 200
        assert r.json()["ok"] is True

        r2 = client.get(f"/dashboard/tickets/{ticket_id}")
        assert r2.status_code == 404

    def test_delete_ticket_not_found(self, client):
        r = client.delete("/dashboard/tickets/TKT-FAKE00")
        assert r.status_code == 404


# ── Tool Assignment via API ───────────────────────────────────

class TestToolAssignmentAPI:
    @patch("proxym.dashboard._tickets_api.ToolExecutor.get")
    @patch("proxym.dashboard._tickets_api.ToolRegistry.get")
    def test_assign_tool(self, mock_registry_get, mock_executor_get, client):
        # Setup mocks
        from types import SimpleNamespace
        tool = SimpleNamespace(name="aider")
        registry = MagicMock()
        registry.get_tool.return_value = tool
        mock_registry_get.return_value = registry
        
        executor = MagicMock()
        executor.start = MagicMock()
        executor.enqueue.return_value = SimpleNamespace(
            id="job-123",
            status="queued",
            tool="aider",
            ticket_id="TKT-test"
        )
        executor.get_jobs_for_ticket.return_value = []
        mock_executor_get.return_value = executor
        
        create_r = client.post("/dashboard/tickets", json={"title": "Assign me"})
        ticket_id = create_r.json()["id"]

        r = client.post(f"/dashboard/tickets/{ticket_id}/assign", json={
            "tool": "aider",
            "agent_mode": "code",
            "model": "google/gemini-3-flash-preview",
        })
        assert r.status_code == 200
        assert r.json()["ok"] is True
        ticket = r.json()["ticket"]
        assert ticket["assigned_tool"]["tool"] == "aider"
        assert ticket["status"] == "in_progress"

    def test_assign_human(self, client):
        create_r = client.post("/dashboard/tickets", json={"title": "Human follow-up"})
        ticket_id = create_r.json()["id"]

        r = client.post(f"/dashboard/tickets/{ticket_id}/assign", json={
            "tool": "human",
            "agent_mode": "manual",
        })
        assert r.status_code == 200
        ticket = r.json()["ticket"]
        assert ticket["assigned_tool"]["tool"] == "human"
        assert ticket["status"] == "in_progress"

    def test_assign_vscode(self, client):
        create_r = client.post("/dashboard/tickets", json={"title": "VS Code task"})
        ticket_id = create_r.json()["id"]

        r = client.post(f"/dashboard/tickets/{ticket_id}/assign", json={
            "tool": "vscode",
            "agent_mode": "debug",
        })
        assert r.status_code == 200
        assert r.json()["ticket"]["assigned_tool"]["tool"] == "vscode"

    @patch("proxym.dashboard._tickets_api.ToolExecutor.get")
    @patch("proxym.dashboard._tickets_api.ToolRegistry.get")
    def test_assign_claude_code(self, mock_registry_get, mock_executor_get, client):
        # Setup mocks
        from types import SimpleNamespace
        tool = SimpleNamespace(name="claude-code")
        registry = MagicMock()
        registry.get_tool.return_value = tool
        mock_registry_get.return_value = registry
        
        executor = MagicMock()
        executor.start = MagicMock()
        executor.enqueue.return_value = SimpleNamespace(
            id="job-claude-123",
            status="queued",
            tool="claude-code",
            ticket_id="TKT-test"
        )
        executor.get_jobs_for_ticket.return_value = []
        mock_executor_get.return_value = executor
        
        create_r = client.post("/dashboard/tickets", json={"title": "Claude Code task"})
        ticket_id = create_r.json()["id"]

        r = client.post(f"/dashboard/tickets/{ticket_id}/assign", json={
            "tool": "claude-code",
            "model": "claude-opus-4-6",
        })
        assert r.status_code == 200
        assert r.json()["ticket"]["assigned_tool"]["tool"] == "claude-code"

    def test_assign_not_found(self, client):
        r = client.post("/dashboard/tickets/TKT-FAKE00/assign", json={"tool": "aider"})
        assert r.status_code == 404


# ── Comments via API ──────────────────────────────────────────

class TestCommentsAPI:
    def test_add_comment(self, client):
        create_r = client.post("/dashboard/tickets", json={"title": "With comments"})
        ticket_id = create_r.json()["id"]

        r = client.post(f"/dashboard/tickets/{ticket_id}/comment", json={
            "author": "aider",
            "content": "Fixed the bug in login.py",
        })
        assert r.status_code == 200
        assert r.json()["ok"] is True

        detail = client.get(f"/dashboard/tickets/{ticket_id}").json()
        assert len(detail["comments"]) == 1
        assert detail["comments"][0]["author"] == "aider"

    def test_add_comment_not_found(self, client):
        r = client.post("/dashboard/tickets/TKT-FAKE00/comment", json={
            "author": "test",
            "content": "test",
        })
        assert r.status_code == 404


# ── Filtering via API ─────────────────────────────────────────

class TestFilteringAPI:
    def _seed_tickets(self, client):
        client.post("/dashboard/tickets", json={
            "title": "Bug A", "status": "todo", "priority": "high", "type": "bug", "tags": ["auth"],
        })
        client.post("/dashboard/tickets", json={
            "title": "Feature B", "status": "in_progress", "priority": "medium", "type": "feature", "tags": ["ui"],
        })
        client.post("/dashboard/tickets", json={
            "title": "Task C", "status": "done", "priority": "low", "type": "task", "tags": ["auth"],
        })

    def test_filter_by_status(self, client):
        self._seed_tickets(client)
        r = client.get("/dashboard/tickets?status=todo")
        assert r.status_code == 200
        assert len(r.json()["tickets"]) == 1

    def test_filter_by_priority(self, client):
        self._seed_tickets(client)
        r = client.get("/dashboard/tickets?priority=high")
        assert len(r.json()["tickets"]) == 1

    def test_filter_by_tag(self, client):
        self._seed_tickets(client)
        r = client.get("/dashboard/tickets?tag=auth")
        assert len(r.json()["tickets"]) == 2

    def test_filter_by_milestone(self, client):
        milestone = client.post("/dashboard/milestones", json={"name": "M1", "goal": "Release"}).json()
        sprint = client.post("/dashboard/sprints", json={"name": "Sprint 1", "milestone_id": milestone["id"]}).json()
        client.post("/dashboard/tickets", json={"title": "Inside milestone", "sprint_id": sprint["id"]})
        client.post("/dashboard/tickets", json={"title": "Outside milestone"})

        r = client.get(f"/dashboard/tickets?milestone_id={milestone['id']}")
        data = r.json()["tickets"]
        assert len(data) == 1
        assert data[0]["milestone_id"] == milestone["id"]


# ── Milestones via API ────────────────────────────────────────

class TestMilestoneAPI:
    def test_list_milestones_empty(self, client):
        r = client.get("/dashboard/milestones")
        assert r.status_code == 200
        assert r.json()["milestones"] == []

    def test_create_get_update_delete_milestone(self, client):
        r = client.post("/dashboard/milestones", json={
            "name": "Release 1",
            "goal": "Ship the grouped browsing flow",
            "start_date": "2026-03-23",
            "end_date": "2026-04-30",
        })
        assert r.status_code == 200
        milestone_id = r.json()["id"]

        get_r = client.get(f"/dashboard/milestones/{milestone_id}")
        assert get_r.status_code == 200
        assert get_r.json()["name"] == "Release 1"
        assert get_r.json()["stats"]["total_tickets"] == 0

        update_r = client.put(f"/dashboard/milestones/{milestone_id}", json={
            "status": "active",
            "goal": "Updated release goal",
        })
        assert update_r.status_code == 200
        assert update_r.json()["status"] == "active"
        assert update_r.json()["goal"] == "Updated release goal"

        delete_r = client.delete(f"/dashboard/milestones/{milestone_id}")
        assert delete_r.status_code == 200
        assert delete_r.json()["ok"] is True

    def test_milestone_groups_sprints_and_tickets(self, client):
        milestone = client.post("/dashboard/milestones", json={"name": "M2"}).json()
        sprint = client.post("/dashboard/sprints", json={"name": "Sprint for milestone", "milestone_id": milestone["id"]}).json()
        ticket = client.post("/dashboard/tickets", json={"title": "Grouped ticket", "sprint_id": sprint["id"]}).json()
        client.post(f"/dashboard/tickets/{ticket['id']}/comment", json={"author": "aider", "content": "Working on it"})

        r = client.get(f"/dashboard/milestones/{milestone['id']}")
        data = r.json()
        assert data["sprints_total"] == 1
        assert data["tickets_total"] == 1
        assert data["stats"]["total_sprints"] == 1
        assert data["stats"]["total_tickets"] == 1


# ── Ticket Export via API ─────────────────────────────────────

class TestTicketExportAPI:
    def test_export_full_ticket_details(self, client):
        milestone = client.post("/dashboard/milestones", json={"name": "Export milestone"}).json()
        sprint = client.post("/dashboard/sprints", json={"name": "Export sprint", "milestone_id": milestone["id"]}).json()
        ticket = client.post("/dashboard/tickets", json={"title": "Export ticket", "sprint_id": sprint["id"], "tags": ["export"]}).json()
        client.post(f"/dashboard/tickets/{ticket['id']}/comment", json={"author": "user", "content": "Need the full export"})

        r = client.get(f"/dashboard/tickets/export?milestone_id={milestone['id']}&view=board&detail=true")
        assert r.status_code == 200
        data = r.json()
        assert data["count"] == 1
        assert data["view"] == "board"
        assert data["filters"]["milestone_id"] == milestone["id"]
        row = data["tickets"][0]
        assert row["title"] == "Export ticket"
        assert row["milestone_name"] == milestone["name"]
        assert row["sprint_name"] == sprint["name"]
        assert row["comments"]
        assert row["board_column"] == row["status"]


# ── Board View via API ────────────────────────────────────────

class TestBoardAPI:
    def test_board_view_empty(self, client):
        r = client.get("/dashboard/tickets/board/view")
        assert r.status_code == 200
        data = r.json()
        assert "todo" in data
        assert "done" in data
        assert all(isinstance(v, list) for v in data.values())

    def test_board_view_with_tickets(self, client):
        client.post("/dashboard/tickets", json={"title": "A", "status": "todo"})
        client.post("/dashboard/tickets", json={"title": "B", "status": "in_progress"})
        client.post("/dashboard/tickets", json={"title": "C", "status": "done"})

        r = client.get("/dashboard/tickets/board/view")
        data = r.json()
        assert len(data["todo"]) == 1
        assert len(data["in_progress"]) == 1
        assert len(data["done"]) == 1


# ── Sprint CRUD via API ──────────────────────────────────────

class TestSprintAPI:
    def test_list_sprints_empty(self, client):
        r = client.get("/dashboard/sprints")
        assert r.status_code == 200
        assert r.json()["sprints"] == []

    def test_create_sprint(self, client):
        r = client.post("/dashboard/sprints", json={
            "name": "Sprint 1",
            "goal": "Fix auth module",
            "start_date": "2026-03-23",
            "end_date": "2026-04-06",
        })
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "Sprint 1"
        assert data["id"].startswith("SPR-")
        assert data["progress_pct"] == 0

    def test_get_sprint_with_stats(self, client):
        sprint_r = client.post("/dashboard/sprints", json={"name": "Test Sprint"})
        sprint_id = sprint_r.json()["id"]

        client.post("/dashboard/tickets", json={"title": "A", "sprint_id": sprint_id})
        client.post("/dashboard/tickets", json={"title": "B", "sprint_id": sprint_id, "status": "done"})

        r = client.get(f"/dashboard/sprints/{sprint_id}")
        assert r.status_code == 200
        data = r.json()
        assert data["tickets_total"] == 2
        assert data["tickets_done"] == 1
        assert "stats" in data
        assert data["stats"]["total_tickets"] == 2

    def test_get_sprint_not_found(self, client):
        r = client.get("/dashboard/sprints/SPR-FAKE00")
        assert r.status_code == 404

    def test_update_sprint(self, client):
        sprint_r = client.post("/dashboard/sprints", json={"name": "Old Name"})
        sprint_id = sprint_r.json()["id"]

        r = client.put(f"/dashboard/sprints/{sprint_id}", json={
            "name": "New Name",
            "status": "active",
        })
        assert r.status_code == 200
        assert r.json()["name"] == "New Name"
        assert r.json()["status"] == "active"

    def test_delete_sprint(self, client):
        sprint_r = client.post("/dashboard/sprints", json={"name": "Delete me"})
        sprint_id = sprint_r.json()["id"]

        r = client.delete(f"/dashboard/sprints/{sprint_id}")
        assert r.status_code == 200
        assert r.json()["ok"] is True


# ── Multi-Tool Workflow Integration via API ───────────────────

class TestMultiToolWorkflowAPI:
    """End-to-end API tests simulating multi-tool collaboration."""

    @patch("proxym.dashboard._tickets_api.ToolExecutor.get")
    @patch("proxym.dashboard._tickets_api.ToolRegistry.get")
    def test_full_workflow_aider_and_vscode(self, mock_registry_get, mock_executor_get, client):
        """Sprint with tasks assigned to aider and vscode."""
        # Setup mocks
        from types import SimpleNamespace
        
        def get_tool(name):
            return SimpleNamespace(name=name)
        
        registry = MagicMock()
        registry.get_tool = get_tool
        mock_registry_get.return_value = registry
        
        executor = MagicMock()
        executor.start = MagicMock()
        executor.enqueue.return_value = SimpleNamespace(
            id="job-workflow-123",
            status="queued",
            tool="aider",
            ticket_id="TKT-test"
        )
        executor.get_jobs_for_ticket.return_value = []
        mock_executor_get.return_value = executor
        # Create sprint
        sprint_r = client.post("/dashboard/sprints", json={
            "name": "Auth Sprint",
            "goal": "Fix all auth issues",
        })
        sprint_id = sprint_r.json()["id"]

        # Create tickets
        t1 = client.post("/dashboard/tickets", json={
            "title": "Refactor login", "sprint_id": sprint_id,
            "type": "refactor", "tags": ["auth"],
        }).json()
        t2 = client.post("/dashboard/tickets", json={
            "title": "Add OAuth tests", "sprint_id": sprint_id,
            "type": "test", "tags": ["auth", "test"],
        }).json()

        # Assign tools
        client.post(f"/dashboard/tickets/{t1['id']}/assign", json={
            "tool": "aider", "model": "google/gemini-3-flash-preview",
        })
        client.post(f"/dashboard/tickets/{t2['id']}/assign", json={
            "tool": "vscode", "agent_mode": "code",
        })

        # Add progress comments
        client.post(f"/dashboard/tickets/{t1['id']}/comment", json={
            "author": "aider", "content": "Refactoring login.py",
        })
        client.post(f"/dashboard/tickets/{t2['id']}/comment", json={
            "author": "vscode", "content": "Writing test_oauth.py",
        })

        # Complete tickets
        client.put(f"/dashboard/tickets/{t1['id']}", json={"status": "done", "actual_hours": 1.0})
        client.put(f"/dashboard/tickets/{t2['id']}", json={"status": "done", "actual_hours": 0.5})

        # Verify sprint progress
        sprint = client.get(f"/dashboard/sprints/{sprint_id}").json()
        assert sprint["tickets_done"] == 2
        assert sprint["progress_pct"] == 100.0

        # Complete sprint
        client.put(f"/dashboard/sprints/{sprint_id}", json={"status": "completed"})
        final = client.get(f"/dashboard/sprints/{sprint_id}").json()
        assert final["status"] == "completed"

    @patch("proxym.dashboard._tickets_api.ToolExecutor.get")
    @patch("proxym.dashboard._tickets_api.ToolRegistry.get")
    def test_claude_code_picks_up_ticket(self, mock_registry_get, mock_executor_get, client):
        """Simulate claude-code reading a ticket and completing it."""
        # Setup mocks
        from types import SimpleNamespace
        
        def get_tool(name):
            return SimpleNamespace(name=name)
        
        registry = MagicMock()
        registry.get_tool = get_tool
        mock_registry_get.return_value = registry
        
        executor = MagicMock()
        executor.start = MagicMock()
        executor.enqueue.return_value = SimpleNamespace(
            id="job-claude-456",
            status="queued",
            tool="claude-code",
            ticket_id="TKT-test"
        )
        executor.get_jobs_for_ticket.return_value = []
        mock_executor_get.return_value = executor
        t = client.post("/dashboard/tickets", json={
            "title": "Implement API pagination",
            "description": "Add limit/offset to all list endpoints",
            "type": "feature",
            "priority": "high",
            "files": ["src/proxym/api/completions.py", "src/proxym/dashboard/__init__.py"],
        }).json()

        client.post(f"/dashboard/tickets/{t['id']}/assign", json={
            "tool": "claude-code",
            "model": "claude-opus-4-6",
        })

        client.post(f"/dashboard/tickets/{t['id']}/comment", json={
            "author": "claude-code",
            "content": "Added pagination to completions.py and dashboard __init__.py",
        })

        client.put(f"/dashboard/tickets/{t['id']}", json={
            "status": "in_review",
        })

        ticket = client.get(f"/dashboard/tickets/{t['id']}").json()
        assert ticket["status"] == "in_review"
        assert ticket["assigned_tool"]["tool"] == "claude-code"
        assert len(ticket["comments"]) == 1

    def test_windsurf_and_cursor_parallel(self, client):
        """Two different tools working in parallel on different tickets."""
        t1 = client.post("/dashboard/tickets", json={
            "title": "Fix CSS layout", "type": "bug",
        }).json()
        t2 = client.post("/dashboard/tickets", json={
            "title": "Add dark mode", "type": "feature",
        }).json()

        client.post(f"/dashboard/tickets/{t1['id']}/assign", json={"tool": "windsurf"})
        client.post(f"/dashboard/tickets/{t2['id']}/assign", json={"tool": "cursor"})

        # Filter by tool
        windsurf_tasks = client.get("/dashboard/tickets?tool=windsurf").json()
        cursor_tasks = client.get("/dashboard/tickets?tool=cursor").json()
        assert len(windsurf_tasks["tickets"]) == 1
        assert len(cursor_tasks["tickets"]) == 1
