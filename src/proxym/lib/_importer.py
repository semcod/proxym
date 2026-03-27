"""Unified importer for various ticket sources via planfile.

This module provides a unified interface to import tickets from:
- code2llm evolution.toon files
- vallm validation reports
- redup duplication reports
- JSON/YAML ticket dumps
- Other planfile-compatible formats

Przykład:
    >>> from proxym.lib import UnifiedImporter, TicketManager
    >>> 
    >>> # Import z code2llm
    >>> importer = UnifiedImporter(tickets=TicketManager())
    >>> tickets = importer.import_from_toon(
    ...     "/path/to/evolution.toon",
    ...     source="code2llm"
    ... )
    >>> 
    >>> # Auto-detekcja formatu
    >>> tickets = importer.import_auto("/path/to/file.yaml")
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from proxym.lib._tickets import TicketManager


@dataclass
class ImportResult:
    """Result of import operation."""
    success: bool
    tickets_created: int
    ticket_ids: list[str]
    source: str
    message: str = ""
    errors: list[str] | None = None


class UnifiedImporter:
    """Unified importer for various ticket sources.
    
    Wraps planfile's importers (code2llm, vallm, redup, json, yaml)
    to provide seamless import into proxym tickets.
    
    Attributes:
        tickets: TicketManager instance
        project_path: Base path for relative imports
    """
    
    def __init__(
        self,
        tickets: TicketManager | None = None,
        project_path: str = ".",
    ):
        """Initialize unified importer.
        
        Args:
            tickets: TicketManager instance (creates new if None)
            project_path: Base path for relative imports
        """
        self.tickets = tickets or TicketManager()
        self.project_path = Path(project_path)
        
        # Try to load planfile importers
        self._planfile_available = False
        self._import_from_source = None
        
        try:
            from planfile.importers import import_from_source
            self._import_from_source = import_from_source
            self._planfile_available = True
        except ImportError:
            pass
    
    def is_available(self) -> bool:
        """Check if planfile importers are available."""
        return self._planfile_available
    
    def import_from_toon(
        self,
        toon_path: str | Path,
        source: str = "code2llm",
        auto_priority: bool = True,
        sprint: str = "backlog",
    ) -> ImportResult:
        """Import tickets from .toon file.
        
        Supports evolution.toon and analysis.toon from:
        - code2llm (NEXT[], HEALTH[] sections)
        - vallm (validation reports)
        - redup (duplication reports)
        
        Args:
            toon_path: Path to .toon or .toon.yaml file
            source: Source type (code2llm, vallm, redup)
            auto_priority: Auto-assign priority based on content
            sprint: Sprint to assign imported tickets
            
        Returns:
            ImportResult with created tickets
        """
        path = Path(toon_path)
        if not path.exists():
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source=source,
                message=f"File not found: {path}",
            )
        
        # Try planfile importer
        if self._planfile_available and self._import_from_source:
            try:
                ticket_dicts = self._import_from_source(
                    str(path),
                    source=source,
                    auto_priority=auto_priority,
                    sprint=sprint,
                )
                return self._create_tickets_from_dicts(ticket_dicts, source)
            except Exception as e:
                return ImportResult(
                    success=False,
                    tickets_created=0,
                    ticket_ids=[],
                    source=source,
                    message=f"Import failed: {e}",
                    errors=[str(e)],
                )
        
        # Fallback: manual parsing for code2llm evolution.toon
        if source == "code2llm":
            return self._parse_code2llm_fallback(path, auto_priority, sprint)
        
        return ImportResult(
            success=False,
            tickets_created=0,
            ticket_ids=[],
            source=source,
            message="Planfile importers not available and no fallback for this source",
        )
    
    def _parse_code2llm_fallback(
        self,
        path: Path,
        auto_priority: bool,
        sprint: str,
    ) -> ImportResult:
        """Fallback parser for code2llm evolution.toon."""
        try:
            content = path.read_text(encoding="utf-8")
            
            ticket_dicts = []
            
            # Parse NEXT[] section
            if "NEXT[" in content:
                in_next = False
                current = {}
                
                for line in content.split("\n"):
                    stripped = line.strip()
                    
                    if stripped.startswith("NEXT["):
                        in_next = True
                        continue
                    
                    if in_next:
                        if stripped == "]":
                            in_next = False
                            if current:
                                ticket_dicts.append(current)
                                current = {}
                            continue
                        
                        # Parse item
                        if stripped and not stripped.startswith("#"):
                            if "=" in stripped:
                                key, value = stripped.split("=", 1)
                                current[key.strip()] = value.strip()
                            else:
                                current["title"] = stripped
            
            # Parse HEALTH[] section
            if "HEALTH[" in content:
                # Add health-related tickets
                pass  # Simplified for fallback
            
            return self._create_tickets_from_dicts(ticket_dicts, "code2llm")
            
        except Exception as e:
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source="code2llm",
                message=f"Fallback parsing failed: {e}",
                errors=[str(e)],
            )
    
    def import_from_json(
        self,
        json_path: str | Path,
    ) -> ImportResult:
        """Import tickets from JSON file.
        
        Args:
            json_path: Path to JSON file with tickets
            
        Returns:
            ImportResult with created tickets
        """
        path = Path(json_path)
        if not path.exists():
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source="json",
                message=f"File not found: {path}",
            )
        
        try:
            with open(path) as f:
                data = json.load(f)
            
            # Handle different JSON structures
            ticket_dicts = []
            
            if isinstance(data, list):
                ticket_dicts = data
            elif isinstance(data, dict):
                if "tickets" in data:
                    ticket_dicts = data["tickets"]
                else:
                    ticket_dicts = [data]
            
            return self._create_tickets_from_dicts(ticket_dicts, "json")
            
        except Exception as e:
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source="json",
                message=f"JSON import failed: {e}",
                errors=[str(e)],
            )
    
    def import_from_yaml(
        self,
        yaml_path: str | Path,
    ) -> ImportResult:
        """Import tickets from YAML file.
        
        Args:
            yaml_path: Path to YAML file with tickets
            
        Returns:
            ImportResult with created tickets
        """
        path = Path(yaml_path)
        if not path.exists():
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source="yaml",
                message=f"File not found: {path}",
            )
        
        try:
            import yaml
            with open(path) as f:
                data = yaml.safe_load(f)
            
            # Handle different YAML structures
            ticket_dicts = []
            
            if isinstance(data, list):
                ticket_dicts = data
            elif isinstance(data, dict):
                if "tickets" in data:
                    ticket_dicts = data["tickets"]
                elif "strategy" in data or "sprints" in data:
                    # Strategy file - extract tasks
                    ticket_dicts = self._extract_from_strategy(data)
                else:
                    ticket_dicts = [data]
            
            return self._create_tickets_from_dicts(ticket_dicts, "yaml")
            
        except ImportError:
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source="yaml",
                message="PyYAML not installed, cannot parse YAML",
            )
        except Exception as e:
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source="yaml",
                message=f"YAML import failed: {e}",
                errors=[str(e)],
            )
    
    def _extract_from_strategy(self, data: dict) -> list[dict]:
        """Extract tickets from strategy YAML structure."""
        tickets = []
        
        sprints = data.get("sprints", [])
        for sprint in sprints:
            for task in sprint.get("tasks", []):
                tickets.append({
                    "title": task.get("name", "Unknown"),
                    "description": task.get("description", ""),
                    "type": task.get("type", "task"),
                    "priority": task.get("priority", "medium"),
                    "sprint": sprint.get("name", "Unknown"),
                })
        
        return tickets
    
    def import_auto(
        self,
        file_path: str | Path,
        **kwargs,
    ) -> ImportResult:
        """Auto-detect format and import.
        
        Detects file type by extension and uses appropriate importer.
        
        Args:
            file_path: Path to file to import
            **kwargs: Additional arguments for specific importers
            
        Returns:
            ImportResult with created tickets
        """
        path = Path(file_path)
        
        if not path.exists():
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source="auto",
                message=f"File not found: {path}",
            )
        
        ext = path.suffix.lower()
        
        # Auto-detect by extension
        if ext in ['.toon', '.toon.yaml', '.toon.yml']:
            source = kwargs.get('source', 'code2llm')
            return self.import_from_toon(path, source=source)
        elif ext == '.json':
            return self.import_from_json(path)
        elif ext in ['.yaml', '.yml']:
            return self.import_from_yaml(path)
        else:
            # Try to detect by content
            try:
                content = path.read_text()
                if content.strip().startswith('{'):
                    return self.import_from_json(path)
                elif '---' in content or content.strip().startswith('strategy:'):
                    return self.import_from_yaml(path)
            except Exception:
                pass
            
            return ImportResult(
                success=False,
                tickets_created=0,
                ticket_ids=[],
                source="auto",
                message=f"Cannot detect format for: {path}",
            )
    
    def _create_tickets_from_dicts(
        self,
        ticket_dicts: list[dict],
        source: str,
    ) -> ImportResult:
        """Create proxym tickets from dict representations."""
        ticket_ids = []
        errors = []
        
        for ticket_dict in ticket_dicts:
            try:
                # Map fields
                title = ticket_dict.get("title", ticket_dict.get("name", "Untitled"))
                description = ticket_dict.get("description", ticket_dict.get("task", ""))
                priority = ticket_dict.get("priority", "medium")
                ticket_type = ticket_dict.get("type", "task")
                
                # Map type
                type_map = {
                    "feature": "feature",
                    "bug": "bug",
                    "tech_debt": "tech_debt",
                    "chore": "task",
                    "documentation": "task",
                    "task": "task",
                    "refactor": "tech_debt",
                }
                mapped_type = type_map.get(ticket_type.lower(), "task")
                
                # Create ticket
                ticket = self.tickets.create(
                    task=description or title,
                    type_=mapped_type,
                    priority=priority,
                    title=title,
                )
                
                # Add import metadata as comment
                self.tickets.comment(
                    ticket.id,
                    f"importer-{source}",
                    f"Imported from {source}\n"
                    f"Original data: {ticket_dict}",
                )
                
                ticket_ids.append(ticket.id)
                
            except Exception as e:
                errors.append(f"Failed to create ticket from {ticket_dict}: {e}")
        
        return ImportResult(
            success=len(errors) == 0,
            tickets_created=len(ticket_ids),
            ticket_ids=ticket_ids,
            source=source,
            message=f"Created {len(ticket_ids)} tickets from {source}",
            errors=errors if errors else None,
        )
    
    def bulk_import(
        self,
        paths: list[str | Path],
        continue_on_error: bool = True,
    ) -> dict[str, ImportResult]:
        """Import from multiple files.
        
        Args:
            paths: List of file paths to import
            continue_on_error: Continue if single file fails
            
        Returns:
            Dict mapping file paths to ImportResults
        """
        results = {}
        
        for path in paths:
            try:
                result = self.import_auto(path)
                results[str(path)] = result
                
                if not result.success and not continue_on_error:
                    break
                    
            except Exception as e:
                results[str(path)] = ImportResult(
                    success=False,
                    tickets_created=0,
                    ticket_ids=[],
                    source="bulk",
                    message=f"Exception: {e}",
                    errors=[str(e)],
                )
                
                if not continue_on_error:
                    break
        
        return results
    
    def get_import_summary(
        self,
        results: dict[str, ImportResult],
    ) -> dict[str, Any]:
        """Get summary of bulk import results.
        
        Args:
            results: Results from bulk_import()
            
        Returns:
            Summary dict with totals and statistics
        """
        total_tickets = sum(r.tickets_created for r in results.values())
        successful = sum(1 for r in results.values() if r.success)
        failed = sum(1 for r in results.values() if not r.success)
        
        by_source = {}
        for r in results.values():
            source = r.source
            if source not in by_source:
                by_source[source] = {"count": 0, "tickets": 0}
            by_source[source]["count"] += 1
            by_source[source]["tickets"] += r.tickets_created
        
        return {
            "files_processed": len(results),
            "files_successful": successful,
            "files_failed": failed,
            "total_tickets_created": total_tickets,
            "by_source": by_source,
            "all_ticket_ids": [
                tid for r in results.values() for tid in r.ticket_ids
            ],
        }
