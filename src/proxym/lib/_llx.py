"""LLX integration for metric-driven LLM model selection.

This module provides a wrapper around LLX (Intelligent LLM router) for
proxym, enabling code-aware model selection based on project metrics.

Przykład:
    >>> from proxym.lib import LlxClient
    >>> 
    >>> # Analiza projektu i wybór modelu
    >>> llx = LlxClient(project_path="./my-project")
    >>> result = llx.select_model()  # Wybiera model na podstawie metryk
    >>> print(f"Wybrano: {result.model_id} (tier: {result.tier})")
    >>> 
    >>> # Generowanie z kodem jako kontekstem
    >>> response = llx.generate(
    ...     prompt="Napisz testy dla tego kodu",
    ...     files=["./src/module.py"],
    ...     tier="balanced"  # lub auto-select
    ... )
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ProjectMetrics:
    """Project metrics used for model selection."""
    total_lines: int = 0
    file_count: int = 0
    avg_complexity: float = 0.0
    max_complexity: float = 0.0
    critical_functions: int = 0
    duplication_percent: float = 0.0
    test_coverage: float = 0.0
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "total_lines": self.total_lines,
            "file_count": self.file_count,
            "avg_complexity": self.avg_complexity,
            "max_complexity": self.max_complexity,
            "critical_functions": self.critical_functions,
            "duplication_percent": self.duplication_percent,
            "test_coverage": self.test_coverage,
        }


@dataclass
class ModelSelectionResult:
    """Result of LLX model selection."""
    tier: str  # premium, balanced, cheap, free, local
    model_id: str
    provider: str
    reasons: list[str] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)
    
    def explain(self) -> str:
        """Human-readable explanation."""
        lines = [f"Selected: {self.tier} → {self.model_id}"]
        for reason in self.reasons:
            lines.append(f"  • {reason}")
        return "\n".join(lines)


class LlxClient:
    """LLX client for metric-driven LLM interactions.
    
    Wraps LLX (github.com/semcod/llx) to provide code-aware model selection
    and unified LLM interface for proxym.
    
    LLX analyzes project metrics (complexity, coupling, coverage) and selects
    the optimal model tier: premium, balanced, cheap, free, or local.
    
    Attributes:
        project_path: Path to project for metrics analysis
        config: LLX configuration
    """
    
    def __init__(
        self,
        project_path: str = ".",
        config: dict[str, Any] | None = None,
    ):
        """Initialize LLX client.
        
        Args:
            project_path: Path to project for metrics analysis
            config: Optional LLX configuration overrides
        """
        self.project_path = Path(project_path)
        self.config = config or {}
        
        # Try to import LLX directly
        self._llx_available = False
        self._analyze_project = None
        self._select_model = None
        
        try:
            from llx import analyze_project, select_model, LlxConfig
            self._analyze_project = analyze_project
            self._select_model = select_model
            self._LlxConfig = LlxConfig
            self._llx_available = True
        except ImportError:
            pass
        
        # Try CLI fallback
        self._llx_cli = self._find_llx_cli()
    
    def _find_llx_cli(self) -> str | None:
        """Find LLX CLI command."""
        # Check if llx is in PATH
        result = subprocess.run(
            ["which", "llx"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            return "llx"
        
        # Check common locations
        paths = [
            "/home/tom/github/semcod/llx/.venv/bin/llx",
            "/usr/local/bin/llx",
            str(Path.home() / ".local/bin/llx"),
        ]
        for path in paths:
            if Path(path).exists():
                return path
        
        return None
    
    def is_available(self) -> bool:
        """Check if LLX is available."""
        return self._llx_available or self._llx_cli is not None
    
    def analyze_project(self) -> ProjectMetrics:
        """Analyze project and return metrics.
        
        Uses LLX code2llm to collect project metrics for model selection.
        
        Returns:
            ProjectMetrics with complexity, coverage, etc.
        """
        if self._llx_available and self._analyze_project:
            try:
                metrics = self._analyze_project(str(self.project_path))
                return ProjectMetrics(
                    total_lines=getattr(metrics, 'total_lines', 0),
                    file_count=getattr(metrics, 'file_count', 0),
                    avg_complexity=getattr(metrics, 'avg_complexity', 0.0),
                    max_complexity=getattr(metrics, 'max_complexity', 0.0),
                    critical_functions=getattr(metrics, 'critical_functions', 0),
                    duplication_percent=getattr(metrics, 'duplication_percent', 0.0),
                    test_coverage=getattr(metrics, 'test_coverage', 0.0),
                )
            except Exception:
                pass
        
        # CLI fallback
        if self._llx_cli:
            try:
                result = subprocess.run(
                    [self._llx_cli, "analyze", "--json"],
                    cwd=self.project_path,
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    data = __import__('json').loads(result.stdout)
                    return ProjectMetrics(
                        total_lines=data.get("total_lines", 0),
                        file_count=data.get("file_count", 0),
                        avg_complexity=data.get("avg_complexity", 0.0),
                        max_complexity=data.get("max_complexity", 0.0),
                    )
            except Exception:
                pass
        
        # Fallback: basic metrics
        return self._basic_metrics()
    
    def _basic_metrics(self) -> ProjectMetrics:
        """Calculate basic metrics without LLX."""
        total_lines = 0
        file_count = 0
        
        for ext in ['.py', '.js', '.ts', '.java']:
            for file_path in self.project_path.rglob(f"*{ext}"):
                if ".venv" in str(file_path) or "node_modules" in str(file_path):
                    continue
                try:
                    total_lines += len(file_path.read_text().split('\n'))
                    file_count += 1
                except Exception:
                    pass
        
        return ProjectMetrics(
            total_lines=total_lines,
            file_count=file_count,
        )
    
    def select_model(
        self,
        metrics: ProjectMetrics | None = None,
        preferred_tier: str | None = None,
    ) -> ModelSelectionResult:
        """Select optimal LLM model based on project metrics.
        
        Uses LLX algorithm to choose between premium/balanced/cheap/free/local
        based on code complexity, test coverage, and project size.
        
        Args:
            metrics: Project metrics (auto-collected if None)
            preferred_tier: Override with specific tier
            
        Returns:
            ModelSelectionResult with selected model and explanation
        """
        if preferred_tier:
            # Use preferred tier directly
            tier_map = {
                "premium": ("anthropic/claude-opus-4", "anthropic"),
                "balanced": ("openrouter/step-3.5-flash:free", "openrouter"),
                "cheap": ("openrouter/step-3.5-flash:free", "openrouter"),
                "free": ("openrouter/step-3.5-flash:free", "openrouter"),
                "local": ("ollama/qwen2.5-coder-3b", "ollama"),
            }
            model_id, provider = tier_map.get(preferred_tier, tier_map["balanced"])
            return ModelSelectionResult(
                tier=preferred_tier,
                model_id=model_id,
                provider=provider,
                reasons=[f"User preferred tier: {preferred_tier}"],
            )
        
        # Use LLX if available
        if self._llx_available and self._select_model:
            try:
                m = metrics or self.analyze_project()
                pf_metrics = self._convert_to_pf_metrics(m)
                result = self._select_model(pf_metrics)
                
                return ModelSelectionResult(
                    tier=result.tier.value if hasattr(result.tier, 'value') else str(result.tier),
                    model_id=result.model_id if hasattr(result, 'model_id') else str(result.model),
                    provider=self._extract_provider(result.model_id if hasattr(result, 'model_id') else str(result.model)),
                    reasons=result.reasons if hasattr(result, 'reasons') else [],
                    scores=result.scores if hasattr(result, 'scores') else {},
                )
            except Exception as e:
                pass
        
        # Algorithmic fallback based on metrics
        m = metrics or self.analyze_project()
        
        if m.max_complexity > 15 or m.critical_functions > 5:
            tier = "premium"
            model_id = "anthropic/claude-opus-4"
            reasons = [f"High complexity: {m.max_complexity}", f"Critical functions: {m.critical_functions}"]
        elif m.total_lines > 10000 or m.avg_complexity > 8:
            tier = "balanced"
            model_id = "openrouter/step-3.5-flash:free"
            reasons = [f"Large codebase: {m.total_lines} lines", f"Avg complexity: {m.avg_complexity}"]
        elif m.total_lines > 1000:
            tier = "cheap"
            model_id = "openrouter/step-3.5-flash:free"
            reasons = [f"Medium codebase: {m.total_lines} lines"]
        else:
            tier = "free"
            model_id = "openrouter/step-3.5-flash:free"
            reasons = [f"Small codebase: {m.total_lines} lines"]
        
        return ModelSelectionResult(
            tier=tier,
            model_id=model_id,
            provider=self._extract_provider(model_id),
            reasons=reasons,
            scores=m.to_dict(),
        )
    
    def _convert_to_pf_metrics(self, metrics: ProjectMetrics) -> Any:
        """Convert to planfile/llx ProjectMetrics."""
        try:
            from llx.analysis.collector import ProjectMetrics as LLXMetrics
            return LLXMetrics(
                total_lines=metrics.total_lines,
                file_count=metrics.file_count,
                avg_complexity=metrics.avg_complexity,
                max_complexity=metrics.max_complexity,
                critical_functions=metrics.critical_functions,
                duplication_percent=metrics.duplication_percent,
                test_coverage=metrics.test_coverage,
            )
        except Exception:
            return metrics
    
    def _extract_provider(self, model_id: str) -> str:
        """Extract provider from model ID."""
        if "/" in model_id:
            return model_id.split("/")[0]
        return "unknown"
    
    def generate(
        self,
        prompt: str,
        files: list[str] | None = None,
        tier: str | None = None,
        model: str | None = None,
        temperature: float = 0.7,
    ) -> dict[str, Any]:
        """Generate LLM response with code context.
        
        Selects model based on project metrics (or specified tier/model),
        includes file contents as context, and returns structured response.
        
        Args:
            prompt: The prompt to send to LLM
            files: List of file paths to include as context
            tier: Override tier (premium/balanced/cheap/free/local)
            model: Override with specific model ID
            temperature: Sampling temperature
            
        Returns:
            Dict with response text, model used, and metadata
        """
        # Select model
        if model:
            selected_model = model
            selected_tier = "custom"
        else:
            selection = self.select_model(preferred_tier=tier)
            selected_model = selection.model_id
            selected_tier = selection.tier
        
        # Build context from files
        context = ""
        if files:
            for file_path in files:
                path = Path(file_path)
                if path.exists():
                    try:
                        content = path.read_text()
                        context += f"\n\n--- {file_path} ---\n{content[:3000]}"
                    except Exception:
                        pass
        
        full_prompt = f"{prompt}\n{context}"
        
        # Try LLX CLI first
        if self._llx_cli:
            try:
                result = subprocess.run(
                    [
                        self._llx_cli, "chat",
                        "--model", selected_model,
                        "--temperature", str(temperature),
                        "--prompt", full_prompt,
                    ],
                    cwd=self.project_path,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                
                return {
                    "response": result.stdout,
                    "model": selected_model,
                    "tier": selected_tier,
                    "success": result.returncode == 0,
                    "error": result.stderr if result.returncode != 0 else None,
                }
            except subprocess.TimeoutExpired:
                return {
                    "response": "",
                    "model": selected_model,
                    "tier": selected_tier,
                    "success": False,
                    "error": "Timeout after 120s",
                }
            except Exception as e:
                pass
        
        # Fallback: use proxym's LLMClient
        try:
            from proxym.lib._llm import LLMClient
            client = LLMClient()
            response = client.chat(
                messages=[{"role": "user", "content": full_prompt}],
                model=selected_model,
                temperature=temperature,
            )
            
            return {
                "response": response,
                "model": selected_model,
                "tier": selected_tier,
                "success": True,
                "error": None,
            }
        except Exception as e:
            return {
                "response": "",
                "model": selected_model,
                "tier": selected_tier,
                "success": False,
                "error": str(e),
            }
    
    def chat(
        self,
        messages: list[dict[str, str]],
        tier: str | None = None,
        **kwargs,
    ) -> str:
        """Chat with LLM using message history.
        
        Args:
            messages: List of {role, content} messages
            tier: Model tier to use
            **kwargs: Additional parameters for generate()
            
        Returns:
            Response text
        """
        # Convert messages to prompt
        prompt_parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            prompt_parts.append(f"{role.upper()}: {content}")
        
        prompt = "\n\n".join(prompt_parts)
        
        result = self.generate(prompt, tier=tier, **kwargs)
        return result.get("response", "")


class UnifiedLLM:
    """Unified LLM interface combining proxym and LLX capabilities.
    
    This class provides a single interface that uses LLX for model selection
    and proxym's LLMClient for execution, giving the best of both worlds:
    - Code-aware model selection (LLX)
    - Consistent API with proxym's existing LLM integration
    
    Example:
        >>> from proxym.lib import UnifiedLLM
        >>> llm = UnifiedLLM(project_path="./my-project")
        >>> 
        >>> # Auto-select model based on project complexity
        >>> response = llm.generate("Refactor this code", files=["./src/main.py"])
        >>> print(f"Used model: {response['model']}")
    """
    
    def __init__(
        self,
        project_path: str = ".",
        default_tier: str = "balanced",
    ):
        """Initialize unified LLM.
        
        Args:
            project_path: Path for metrics analysis
            default_tier: Default tier if LLX unavailable
        """
        self.project_path = Path(project_path)
        self.default_tier = default_tier
        
        # Initialize both clients
        self.llx = LlxClient(project_path)
        
        try:
            from proxym.lib._llm import LLMClient
            self._proxym_llm = LLMClient()
        except Exception:
            self._proxym_llm = None
    
    def generate(
        self,
        prompt: str,
        files: list[str] | None = None,
        tier: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        """Generate with automatic model selection."""
        return self.llx.generate(
            prompt=prompt,
            files=files,
            tier=tier or self.default_tier,
            **kwargs
        )
    
    def select_model_for_task(
        self,
        task_description: str,
        files: list[str] | None = None,
    ) -> ModelSelectionResult:
        """Select best model for specific task.
        
        Analyzes task description and optionally file complexity
        to recommend the optimal model tier.
        
        Args:
            task_description: Description of the task
            files: Files involved in the task
            
        Returns:
            ModelSelectionResult with recommendation
        """
        # Check for keywords indicating complexity
        complex_keywords = ['refactor', 'architecture', 'design pattern', 'performance', 'security']
        simple_keywords = ['typo', 'comment', 'format', 'rename', 'style']
        
        task_lower = task_description.lower()
        
        is_complex = any(kw in task_lower for kw in complex_keywords)
        is_simple = any(kw in task_lower for kw in simple_keywords)
        
        # Get project metrics
        metrics = self.llx.analyze_project()
        
        # Adjust tier based on task + metrics
        if is_complex or metrics.max_complexity > 10:
            preferred = "premium"
        elif is_simple and metrics.total_lines < 5000:
            preferred = "cheap"
        else:
            preferred = self.default_tier
        
        return self.llx.select_model(preferred_tier=preferred)
