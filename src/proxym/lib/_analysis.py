"""CI and File Analysis integration via planfile backends.

This module provides wrappers around planfile's CI and analysis modules,
enabling automated ticket creation from test failures and code analysis.

Przykład:
    >>> from proxym.lib import CIIntegration, TicketManager
    >>> 
    >>> # CI z auto-ticketami
    >>> ci = CIIntegration(project_path="./my-project")
    >>> result = ci.run_tests_and_create_tickets()
    >>> 
    >>> # Analiza kodu i generowanie ticketów
    >>> from proxym.lib import FileAnalyzer
    >>> analyzer = FileAnalyzer()
    >>> issues = analyzer.analyze_directory("./src")
    >>> for issue in issues:
    ...     tickets.create(issue.title, type_="tech_debt")
"""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from proxym.lib._tickets import TicketManager


@dataclass
class TestResult:
    """Result of test execution."""
    passed: bool
    failed_tests: list[str] = field(default_factory=list)
    coverage: float = 0.0
    output: str = ""
    metrics: dict[str, Any] = field(default_factory=dict)


@dataclass
class BugReport:
    """Generated bug report from test failures."""
    title: str
    description: str
    files: list[str] = field(default_factory=list)
    test_names: list[str] = field(default_factory=list)
    severity: str = "medium"


@dataclass
class CodeIssue:
    """Code issue extracted from analysis."""
    title: str
    description: str
    file_path: str
    line_number: int | None = None
    issue_type: str = "tech_debt"  # bug, tech_debt, todo, fixme
    severity: str = "medium"


class CIIntegration:
    """CI/CD integration with automatic ticket creation from test failures.
    
    Wraps planfile's CIRunner functionality for proxym ticket system.
    
    Attributes:
        project_path: Path to project root
        tickets: TicketManager instance
        max_iterations: Max CI loop iterations
        auto_fix: Attempt auto-fix with LLM
    """
    
    def __init__(
        self,
        project_path: str = ".",
        tickets: TicketManager | None = None,
        max_iterations: int = 3,
        auto_fix: bool = False,
    ):
        """Initialize CI integration.
        
        Args:
            project_path: Path to project with tests
            tickets: TicketManager instance (creates new if None)
            max_iterations: Maximum CI loop iterations
            auto_fix: Attempt to auto-fix bugs using LLM
        """
        self.project_path = Path(project_path)
        self.tickets = tickets or TicketManager()
        self.max_iterations = max_iterations
        self.auto_fix = auto_fix
        
        # Try to load planfile CIRunner if available
        self._ci_runner = None
        try:
            from planfile.ci import CIRunner
            strategy_path = self.project_path / "strategy.yaml"
            if strategy_path.exists():
                self._ci_runner = CIRunner(
                    strategy_path=str(strategy_path),
                    project_path=str(self.project_path),
                    max_iterations=max_iterations,
                    auto_fix=auto_fix,
                )
        except Exception:
            pass
    
    def run_tests(self) -> TestResult:
        """Run tests and return results.
        
        Uses pytest with coverage. Falls back to planfile CIRunner if available.
        
        Returns:
            TestResult with pass/fail status and metrics
        """
        # Try planfile CIRunner first
        if self._ci_runner:
            try:
                result = self._ci_runner.run_tests()
                return TestResult(
                    passed=result.passed,
                    failed_tests=result.failed_tests,
                    coverage=result.coverage,
                    output=result.output,
                    metrics=result.metrics,
                )
            except Exception:
                pass
        
        # Fallback: run pytest directly
        cmd = [
            "python", "-m", "pytest",
            "--cov=src",
            "--cov-report=json",
            "--cov-report=term-missing",
            "-v"
        ]
        
        result = subprocess.run(
            cmd, cwd=self.project_path,
            capture_output=True, text=True
        )
        
        # Parse failed tests
        failed_tests = []
        for line in result.stdout.split('\n'):
            if "FAILED" in line and "::" in line:
                test_name = line.split("FAILED")[1].strip().split()[0]
                failed_tests.append(test_name)
        
        # Parse coverage
        coverage = 0.0
        coverage_file = self.project_path / "coverage.json"
        if coverage_file.exists():
            try:
                coverage_data = json.loads(coverage_file.read_text())
                coverage = coverage_data.get("totals", {}).get("percent_covered", 0.0)
            except Exception:
                pass
        
        return TestResult(
            passed=result.returncode == 0,
            failed_tests=failed_tests,
            coverage=coverage,
            output=result.stdout + result.stderr,
        )
    
    def generate_bug_report(self, test_result: TestResult) -> BugReport:
        """Generate bug report from test failures.
        
        Uses LLM to analyze failures if planfile CIRunner available,
        otherwise creates simple report.
        
        Args:
            test_result: Result from run_tests()
            
        Returns:
            BugReport with title, description, affected files
        """
        if self._ci_runner and test_result.failed_tests:
            try:
                # Use planfile's bug report generation
                metrics = {"coverage": test_result.coverage}
                pf_result = self._ci_runner.generate_bug_report(
                    test_result=type('obj', (object,), {
                        'passed': test_result.passed,
                        'failed_tests': test_result.failed_tests,
                        'coverage': test_result.coverage,
                        'output': test_result.output,
                        'metrics': test_result.metrics,
                    })(),
                    metrics=metrics
                )
                return BugReport(
                    title=pf_result.title,
                    description=pf_result.description,
                    files=pf_result.files,
                    test_names=pf_result.test_names,
                    severity=pf_result.severity,
                )
            except Exception:
                pass
        
        # Fallback: simple bug report
        if not test_result.failed_tests:
            return BugReport(
                title="All tests passed",
                description="No test failures detected",
                severity="low"
            )
        
        return BugReport(
            title=f"Test failures: {len(test_result.failed_tests)} tests failed",
            description=f"Failed tests:\n" + "\n".join(f"- {t}" for t in test_result.failed_tests),
            test_names=test_result.failed_tests,
            severity="high" if len(test_result.failed_tests) > 5 else "medium"
        )
    
    def create_tickets_from_bug_report(
        self,
        bug_report: BugReport,
        create_individual: bool = True,
    ) -> list[str]:
        """Create proxym tickets from bug report.
        
        Args:
            bug_report: Bug report to convert to tickets
            create_individual: Create separate ticket for each test failure
            
        Returns:
            List of created ticket IDs
        """
        ticket_ids = []
        
        if not bug_report.test_names:
            return ticket_ids
        
        if create_individual and len(bug_report.test_names) > 1:
            # Create individual tickets for each failure
            for test_name in bug_report.test_names:
                ticket = self.tickets.create(
                    task=f"Fix test: {test_name}",
                    type_="bug",
                    priority="critical" if bug_report.severity == "critical" else "high",
                    title=f"Fix: {test_name}",
                    files=bug_report.files,
                )
                self.tickets.comment(
                    ticket.id,
                    "ci-runner",
                    f"Failed test: {test_name}\n\n{bug_report.description[:500]}"
                )
                ticket_ids.append(ticket.id)
        else:
            # Create single summary ticket
            ticket = self.tickets.create(
                task=bug_report.title,
                type_="bug",
                priority="critical" if bug_report.severity == "critical" else "high",
                title=bug_report.title,
                files=bug_report.files,
            )
            self.tickets.comment(
                ticket.id,
                "ci-runner",
                f"{bug_report.description}\n\nFiles: {', '.join(bug_report.files)}"
            )
            ticket_ids.append(ticket.id)
        
        return ticket_ids
    
    def run_tests_and_create_tickets(
        self,
        create_individual: bool = True,
    ) -> dict[str, Any]:
        """Run tests and create tickets for failures.
        
        Main entry point for CI integration. Runs tests, generates
        bug reports, and creates proxym tickets.
        
        Args:
            create_individual: Create separate ticket per failure
            
        Returns:
            Dict with test results and created ticket IDs
        """
        test_result = self.run_tests()
        
        result = {
            "tests_passed": test_result.passed,
            "coverage": test_result.coverage,
            "failed_tests": test_result.failed_tests,
            "tickets_created": [],
            "bug_report": None,
        }
        
        if not test_result.passed:
            bug_report = self.generate_bug_report(test_result)
            result["bug_report"] = {
                "title": bug_report.title,
                "severity": bug_report.severity,
                "test_count": len(bug_report.test_names),
            }
            
            tickets = self.create_tickets_from_bug_report(
                bug_report,
                create_individual=create_individual
            )
            result["tickets_created"] = tickets
        
        return result
    
    def run_ci_loop(
        self,
        max_iterations: int | None = None,
    ) -> dict[str, Any]:
        """Run CI loop with auto-fix attempts.
        
        Runs tests in a loop, creating tickets and optionally
        attempting auto-fix until tests pass or max iterations.
        
        Args:
            max_iterations: Override default max iterations
            
        Returns:
            Full CI loop results
        """
        max_iter = max_iterations or self.max_iterations
        
        if self._ci_runner:
            try:
                # Use planfile's full CI loop
                return self._ci_runner.run_loop()
            except Exception:
                pass
        
        # Fallback: simple loop
        results = {
            "iterations": [],
            "success": False,
            "total_iterations": 0,
            "tickets_created": [],
        }
        
        for iteration in range(1, max_iter + 1):
            iter_result = self.run_tests_and_create_tickets()
            iter_result["iteration"] = iteration
            results["iterations"].append(iter_result)
            results["tickets_created"].extend(iter_result["tickets_created"])
            
            if iter_result["tests_passed"]:
                results["success"] = True
                results["total_iterations"] = iteration
                break
        
        if not results["success"]:
            results["total_iterations"] = max_iter
        
        return results


class FileAnalyzer:
    """File analysis with automatic ticket creation.
    
    Wraps planfile's FileAnalyzer and ExternalToolRunner to extract
    issues from code and create proxym tickets.
    
    Attributes:
        project_path: Path to analyze
        tickets: TicketManager instance
    """
    
    def __init__(
        self,
        project_path: str = ".",
        tickets: TicketManager | None = None,
    ):
        """Initialize file analyzer.
        
        Args:
            project_path: Path to analyze
            tickets: TicketManager instance
        """
        self.project_path = Path(project_path)
        self.tickets = tickets or TicketManager()
        
        # Try to load planfile analyzers
        self._file_analyzer = None
        self._external_tools = None
        try:
            from planfile.analysis.file_analyzer import FileAnalyzer as PFFileAnalyzer
            self._file_analyzer = PFFileAnalyzer()
        except Exception:
            pass
        
        try:
            from planfile.analysis.external_tools import ExternalToolRunner
            self._external_tools = ExternalToolRunner(self.project_path)
        except Exception:
            pass
    
    def analyze_file(self, file_path: str | Path) -> list[CodeIssue]:
        """Analyze single file for issues.
        
        Extracts TODO, FIXME, and other patterns from code files.
        
        Args:
            file_path: Path to file to analyze
            
        Returns:
            List of CodeIssue objects
        """
        path = Path(file_path)
        issues = []
        
        if not path.exists():
            return issues
        
        # Try planfile analyzer first
        if self._file_analyzer:
            try:
                pf_issues, _, _ = self._file_analyzer.analyze_file(path)
                for issue in pf_issues:
                    issues.append(CodeIssue(
                        title=issue.title if hasattr(issue, 'title') else str(issue),
                        description=issue.description if hasattr(issue, 'description') else "",
                        file_path=str(path),
                        line_number=issue.line if hasattr(issue, 'line') else None,
                        issue_type="bug" if "bug" in str(issue).lower() else "tech_debt",
                        severity=issue.severity if hasattr(issue, 'severity') else "medium",
                    ))
                return issues
            except Exception:
                pass
        
        # Fallback: simple regex analysis
        try:
            content = path.read_text()
            lines = content.split('\n')
            
            patterns = [
                (r'TODO[\s:]*(.+)', 'todo', 'low'),
                (r'FIXME[\s:]*(.+)', 'fixme', 'high'),
                (r'HACK[\s:]*(.+)', 'tech_debt', 'medium'),
                (r'XXX[\s:]*(.+)', 'tech_debt', 'medium'),
                (r'BUG[\s:]*(.+)', 'bug', 'critical'),
            ]
            
            import re
            for line_num, line in enumerate(lines, 1):
                for pattern, issue_type, severity in patterns:
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match:
                        issues.append(CodeIssue(
                            title=f"{issue_type.upper()}: {match.group(1).strip()[:50]}",
                            description=f"Found in {path}:{line_num}",
                            file_path=str(path),
                            line_number=line_num,
                            issue_type=issue_type,
                            severity=severity,
                        ))
        except Exception:
            pass
        
        return issues
    
    def analyze_directory(
        self,
        directory: str | Path | None = None,
        extensions: list[str] | None = None,
    ) -> list[CodeIssue]:
        """Analyze directory for code issues.
        
        Scans all files with given extensions and extracts issues.
        
        Args:
            directory: Directory to scan (default: project_path)
            extensions: File extensions to analyze (default: .py)
            
        Returns:
            List of all found CodeIssue objects
        """
        dir_path = Path(directory) if directory else self.project_path
        exts = extensions or ['.py']
        
        all_issues = []
        
        for ext in exts:
            for file_path in dir_path.rglob(f"*{ext}"):
                if ".venv" in str(file_path) or "__pycache__" in str(file_path):
                    continue
                issues = self.analyze_file(file_path)
                all_issues.extend(issues)
        
        return all_issues
    
    def run_external_analysis(self) -> dict[str, Any]:
        """Run external code analysis tools.
        
        Uses code2llm, vallm, redup if available through planfile.
        
        Returns:
            Dict with metrics from all tools
        """
        if self._external_tools:
            try:
                results = self._external_tools.run_all()
                return {
                    "code2llm": {
                        "complexity": results.cc_average if hasattr(results, 'cc_average') else 0,
                        "critical_functions": results.critical_functions if hasattr(results, 'critical_functions') else 0,
                    },
                    "vallm": {
                        "errors": results.validation_errors if hasattr(results, 'validation_errors') else 0,
                        "warnings": results.validation_warnings if hasattr(results, 'validation_warnings') else 0,
                    },
                    "redup": {
                        "duplication_groups": results.duplication_groups if hasattr(results, 'duplication_groups') else 0,
                    },
                }
            except Exception:
                pass
        
        return {"code2llm": {}, "vallm": {}, "redup": {}}
    
    def create_tickets_from_issues(
        self,
        issues: list[CodeIssue],
        dry_run: bool = False,
    ) -> list[str]:
        """Create proxym tickets from code issues.
        
        Args:
            issues: List of CodeIssue to convert
            dry_run: If True, only return what would be created
            
        Returns:
            List of created ticket IDs
        """
        ticket_ids = []
        
        for issue in issues:
            if dry_run:
                ticket_ids.append(f"DRY-RUN: {issue.title}")
                continue
            
            # Map issue type to ticket type
            type_map = {
                'bug': 'bug',
                'todo': 'task',
                'fixme': 'bug',
                'tech_debt': 'tech_debt',
            }
            ticket_type = type_map.get(issue.issue_type, 'task')
            
            # Map severity to priority
            priority_map = {
                'critical': 'critical',
                'high': 'high',
                'medium': 'medium',
                'low': 'low',
            }
            priority = priority_map.get(issue.severity, 'medium')
            
            ticket = self.tickets.create(
                task=issue.title,
                type_=ticket_type,
                priority=priority,
                title=issue.title,
                files=[issue.file_path] if issue.file_path else [],
            )
            
            self.tickets.comment(
                ticket.id,
                "file-analyzer",
                f"**File:** {issue.file_path}\n"
                f"**Line:** {issue.line_number}\n"
                f"**Type:** {issue.issue_type}\n\n"
                f"{issue.description}"
            )
            
            ticket_ids.append(ticket.id)
        
        return ticket_ids
    
    def analyze_and_create_tickets(
        self,
        directory: str | Path | None = None,
        extensions: list[str] | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """Analyze code and create tickets for found issues.
        
        Main entry point for file analysis. Scans directory,
        extracts issues, and creates tickets.
        
        Args:
            directory: Directory to scan
            extensions: File extensions to analyze
            dry_run: Preview without creating tickets
            
        Returns:
            Results with issues found and tickets created
        """
        issues = self.analyze_directory(directory, extensions)
        ticket_ids = self.create_tickets_from_issues(issues, dry_run)
        
        return {
            "issues_found": len(issues),
            "tickets_created": len(ticket_ids),
            "ticket_ids": ticket_ids,
            "issues": [
                {
                    "title": i.title,
                    "type": i.issue_type,
                    "severity": i.severity,
                    "file": i.file_path,
                }
                for i in issues
            ],
        }
