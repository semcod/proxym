"""Doctor command - comprehensive system diagnostics for Proxym.

Checks configuration, connectivity, and health of all components.
"""
from __future__ import annotations

import os
import sys
import json
import socket
import subprocess
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlparse

import httpx
import structlog

from proxym.config import get_settings
from proxym.cli.config_validate import ConfigValidator, ConfigIssue

logger = structlog.get_logger()


class CheckResult(NamedTuple):
    """Result of a health check."""
    name: str
    status: str  # ok, warning, error
    message: str
    fix: str | None = None


class SystemDoctor:
    """Comprehensive system diagnostics for Proxym."""
    
    def __init__(self):
        self.checks: list[CheckResult] = []
        self.env_vars: dict[str, str] = {}
        self._load_env()
    
    def _load_env(self):
        """Load environment variables from .env."""
        env_path = Path(".env")
        if env_path.exists():
            content = env_path.read_text()
            for line in content.split('\n'):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, _, value = line.partition('=')
                    self.env_vars[key] = value.strip().strip('"\'')
    
    def run_all_checks(self) -> list[CheckResult]:
        """Run all diagnostic checks."""
        self.checks = []
        
        self._check_env_file()
        self._check_required_config()
        self._check_llm_providers()
        self._check_proxy_server()
        self._check_llm_backend()
        self._check_docker()
        self._check_data_directory()
        self._check_git_repository()
        self._check_node_version()
        self._check_python_deps()
        
        return self.checks
    
    def _check_env_file(self):
        """Check if .env file exists and is readable."""
        env_path = Path(".env")
        if not env_path.exists():
            self.checks.append(CheckResult(
                name=".env file",
                status="error",
                message=".env file not found in current directory",
                fix="Create .env file: cp .env.example .env && edit with your API keys"
            ))
        elif not env_path.read_text().strip():
            self.checks.append(CheckResult(
                name=".env file",
                status="error",
                message=".env file is empty",
                fix="Add required configuration: AI_PROXY_MASTER_KEY and LLM provider keys"
            ))
        else:
            self.checks.append(CheckResult(
                name=".env file",
                status="ok",
                message=f".env file exists ({len(self.env_vars)} variables loaded)"
            ))
    
    def _check_required_config(self):
        """Check required configuration keys."""
        required = ["AI_PROXY_MASTER_KEY"]
        missing = [k for k in required if not self.env_vars.get(k)]
        
        if missing:
            self.checks.append(CheckResult(
                name="Required config",
                status="error",
                message=f"Missing required keys: {', '.join(missing)}",
                fix="Add to .env: AI_PROXY_MASTER_KEY=sk-proxy-..."
            ))
        else:
            key = self.env_vars.get("AI_PROXY_MASTER_KEY", "")
            if key.startswith("sk-or-"):
                self.checks.append(CheckResult(
                    name="Master key",
                    status="warning",
                    message="Using external OpenRouter key - dashboard SSE may not work",
                    fix="Generate local key: proxym keys generate"
                ))
            elif not key.startswith("sk-proxy-"):
                self.checks.append(CheckResult(
                    name="Master key",
                    status="warning",
                    message="Master key format may be invalid",
                    fix="Generate new key: proxym keys generate"
                ))
            else:
                self.checks.append(CheckResult(
                    name="Master key",
                    status="ok",
                    message="AI_PROXY_MASTER_KEY configured (local format)"
                ))
    
    def _check_llm_providers(self):
        """Check LLM provider API keys."""
        providers = {
            "OPENROUTER_API_KEY": "OpenRouter",
            "ANTHROPIC_API_KEY": "Anthropic",
            "OPENAI_API_KEY": "OpenAI",
            "GOOGLE_AI_API_KEY": "Google AI",
            "MISTRAL_API_KEY": "Mistral",
        }
        
        configured = []
        for key, name in providers.items():
            if self.env_vars.get(key):
                configured.append(name)
        
        if not configured:
            self.checks.append(CheckResult(
                name="LLM providers",
                status="error",
                message="No LLM provider API keys configured",
                fix="Add at least one: OPENROUTER_API_KEY, ANTHROPIC_API_KEY, OPENAI_API_KEY, etc."
            ))
        else:
            self.checks.append(CheckResult(
                name="LLM providers",
                status="ok",
                message=f"Configured: {', '.join(configured)}"
            ))
    
    def _check_proxy_server(self):
        """Check if proxy server is running and reachable."""
        proxy_url = self.env_vars.get("AI_PROXY_URL", "http://localhost:4000")
        
        try:
            parsed = urlparse(proxy_url)
            host = parsed.hostname or "localhost"
            port = parsed.port or 4000
            
            # Try to connect
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((host, port))
            sock.close()
            
            if result != 0:
                self.checks.append(CheckResult(
                    name="Proxy server",
                    status="error",
                    message=f"Server not reachable at {host}:{port} (connection refused)",
                    fix=f"Start server: proxym serve (expected on {proxy_url})"
                ))
                return
            
            # Try HTTP health check
            try:
                r = httpx.get(f"{proxy_url}/health", timeout=5)
                if r.status_code == 200:
                    data = r.json()
                    version = data.get("version", "unknown")
                    self.checks.append(CheckResult(
                        name="Proxy server",
                        status="ok",
                        message=f"Running at {proxy_url} (version: {version})"
                    ))
                else:
                    self.checks.append(CheckResult(
                        name="Proxy server",
                        status="warning",
                        message=f"Server responds but health check failed (HTTP {r.status_code})",
                        fix="Check server logs for errors"
                    ))
            except Exception as e:
                self.checks.append(CheckResult(
                    name="Proxy server",
                    status="warning",
                    message=f"Port open but HTTP check failed: {e}",
                    fix="Server may be starting up - wait a moment and retry"
                ))
                
        except Exception as e:
            self.checks.append(CheckResult(
                name="Proxy server",
                status="error",
                message=f"Failed to check server: {e}",
                fix="Check AI_PROXY_URL format in .env"
            ))
    
    def _check_llm_backend(self):
        """Check LLM backend connectivity."""
        proxy_url = self.env_vars.get("AI_PROXY_URL", "http://localhost:4000")
        master_key = self.env_vars.get("AI_PROXY_MASTER_KEY", "")
        
        if not master_key:
            self.checks.append(CheckResult(
                name="LLM backend",
                status="error",
                message="Cannot test LLM - no master key configured",
                fix="Add AI_PROXY_MASTER_KEY to .env"
            ))
            return
        
        try:
            r = httpx.post(
                f"{proxy_url}/v1/chat/completions",
                headers={"Authorization": f"Bearer {master_key}"},
                json={
                    "model": "cheap",
                    "messages": [{"role": "user", "content": "test"}],
                    "max_tokens": 5
                },
                timeout=10
            )
            
            if r.status_code == 200:
                self.checks.append(CheckResult(
                    name="LLM backend",
                    status="ok",
                    message="LLM API responding correctly"
                ))
            elif r.status_code == 401:
                self.checks.append(CheckResult(
                    name="LLM backend",
                    status="error",
                    message="Authentication failed - invalid master key",
                    fix="Check AI_PROXY_MASTER_KEY or generate new: proxym keys generate"
                ))
            elif r.status_code == 429:
                self.checks.append(CheckResult(
                    name="LLM backend",
                    status="warning",
                    message="Rate limited by LLM provider",
                    fix="Wait a moment and retry, or check provider quotas"
                ))
            else:
                error = r.json().get("error", {}).get("message", f"HTTP {r.status_code}")
                self.checks.append(CheckResult(
                    name="LLM backend",
                    status="error",
                    message=f"LLM error: {error}",
                    fix="Check LLM provider API key configuration"
                ))
        except httpx.ConnectError:
            self.checks.append(CheckResult(
                name="LLM backend",
                status="error",
                message="Cannot connect to proxy server",
                fix="Start server: proxym serve"
            ))
        except Exception as e:
            self.checks.append(CheckResult(
                name="LLM backend",
                status="warning",
                message=f"Test failed: {e}",
                fix="May be transient error - retry or check logs"
            ))
    
    def _check_docker(self):
        """Check Docker availability."""
        try:
            result = subprocess.run(
                ["docker", "version"],
                capture_output=True,
                timeout=5
            )
            if result.returncode == 0:
                self.checks.append(CheckResult(
                    name="Docker",
                    status="ok",
                    message="Docker daemon is running"
                ))
            else:
                self.checks.append(CheckResult(
                    name="Docker",
                    status="warning",
                    message="Docker installed but daemon not accessible",
                    fix="Start Docker: sudo systemctl start docker (Linux) or launch Docker Desktop"
                ))
        except FileNotFoundError:
            self.checks.append(CheckResult(
                name="Docker",
                status="warning",
                message="Docker not installed or not in PATH",
                fix="Install Docker for containerized tools (optional)"
            ))
        except Exception as e:
            self.checks.append(CheckResult(
                name="Docker",
                status="warning",
                message=f"Docker check failed: {e}",
                fix="Check Docker installation"
            ))
    
    def _check_data_directory(self):
        """Check data directory permissions."""
        data_dir = Path("data")
        if not data_dir.exists():
            self.checks.append(CheckResult(
                name="Data directory",
                status="warning",
                message="Data directory not found",
                fix="Create directory: mkdir data"
            ))
        elif not os.access(data_dir, os.W_OK):
            self.checks.append(CheckResult(
                name="Data directory",
                status="error",
                message="Data directory not writable",
                fix="Fix permissions: chmod 755 data && chown $USER data"
            ))
        else:
            self.checks.append(CheckResult(
                name="Data directory",
                status="ok",
                message=f"Data directory ready ({len(list(data_dir.iterdir()))} files)"
            ))
    
    def _check_git_repository(self):
        """Check git repository for dashboard features."""
        git_dir = Path(".git")
        if not git_dir.exists():
            self.checks.append(CheckResult(
                name="Git repository",
                status="warning",
                message="Not a git repository - dashboard git sync won't work",
                fix="Initialize git: git init && git add . && git commit -m 'initial'"
            ))
        else:
            try:
                result = subprocess.run(
                    ["git", "log", "--oneline", "-1"],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if result.returncode == 0:
                    commit = result.stdout.strip()[:40]
                    self.checks.append(CheckResult(
                        name="Git repository",
                        status="ok",
                        message=f"Git initialized (last commit: {commit})"
                    ))
                else:
                    self.checks.append(CheckResult(
                        name="Git repository",
                        status="warning",
                        message="Git directory exists but no commits",
                        fix="Create initial commit: git add . && git commit -m 'initial'"
                    ))
            except Exception:
                self.checks.append(CheckResult(
                    name="Git repository",
                    status="ok",
                    message="Git repository present"
                ))
    
    def _check_node_version(self):
        """Check Node.js version for dashboard build."""
        try:
            result = subprocess.run(
                ["node", "--version"],
                capture_output=True,
                text=True,
                timeout=2
            )
            if result.returncode == 0:
                version = result.stdout.strip().lstrip('v')
                major = int(version.split('.')[0])
                if major >= 18:
                    self.checks.append(CheckResult(
                        name="Node.js",
                        status="ok",
                        message=f"Node.js v{version} (compatible)"
                    ))
                else:
                    self.checks.append(CheckResult(
                        name="Node.js",
                        status="warning",
                        message=f"Node.js v{version} (recommended: v18+)",
                        fix="Upgrade Node.js: nvm install 20"
                    ))
            else:
                self.checks.append(CheckResult(
                    name="Node.js",
                    status="warning",
                    message="Node.js check failed",
                    fix="Install Node.js v18+ for dashboard development"
                ))
        except FileNotFoundError:
            self.checks.append(CheckResult(
                name="Node.js",
                status="info",
                message="Node.js not installed (optional for dashboard dev)",
                fix="Install Node.js v18+ if working on dashboard"
            ))
    
    def _check_python_deps(self):
        """Check Python dependencies."""
        try:
            import proxym
            self.checks.append(CheckResult(
                name="Python deps",
                status="ok",
                message="proxym package importable"
            ))
        except ImportError as e:
            self.checks.append(CheckResult(
                name="Python deps",
                status="error",
                message=f"Cannot import proxym: {e}",
                fix="Install dependencies: pip install -e ."
            ))
    
    def print_report(self):
        """Print formatted diagnostic report."""
        print("\n" + "═" * 60)
        print("  🔍 PROXYM SYSTEM DIAGNOSTICS")
        print("═" * 60 + "\n")
        
        # Group by status
        ok = [c for c in self.checks if c.status == "ok"]
        warnings = [c for c in self.checks if c.status == "warning"]
        errors = [c for c in self.checks if c.status == "error"]
        
        # Print errors first
        if errors:
            print(f"\033[0;31m✗ {len(errors)} CRITICAL ISSUE(S)\033[0m")
            for check in errors:
                print(f"\n  \033[1m{check.name}\033[0m")
                print(f"  → {check.message}")
                if check.fix:
                    print(f"  \033[2m  Fix: {check.fix}\033[0m")
            print()
        
        # Print warnings
        if warnings:
            print(f"\033[0;33m⚠ {len(warnings)} WARNING(S)\033[0m")
            for check in warnings:
                print(f"\n  \033[1m{check.name}\033[0m")
                print(f"  → {check.message}")
                if check.fix:
                    print(f"  \033[2m  Fix: {check.fix}\033[0m")
            print()
        
        # Print OK checks (compact)
        if ok:
            print(f"\033[0;32m✓ {len(ok)} CHECK(S) PASSED\033[0m")
            for check in ok:
                print(f"  • {check.name}: {check.message}")
            print()
        
        # Summary
        print("─" * 60)
        if errors:
            print("\033[0;31mStatus: NOT READY - fix critical issues before using\033[0m")
        elif warnings:
            print("\033[0;33mStatus: FUNCTIONAL with warnings\033[0m")
        else:
            print("\033[0;32mStatus: ALL SYSTEMS OPERATIONAL\033[0m")
        print("─" * 60 + "\n")
        
        # Quick actions
        if errors or warnings:
            print("Quick actions:")
            print("  proxym keys init     # Initialize API keys")
            print("  proxym serve         # Start the proxy server")
            print("  proxym chat          # Test LLM connectivity")
        print()


def cmd_doctor(args=None):
    """Run comprehensive system diagnostics."""
    doctor = SystemDoctor()
    doctor.run_all_checks()
    doctor.print_report()
    
    # Exit with error code if critical issues found
    errors = [c for c in doctor.checks if c.status == "error"]
    if errors:
        sys.exit(1)
