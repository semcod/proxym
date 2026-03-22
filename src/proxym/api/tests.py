"""Diagnostic endpoints for testing VS Code, LLM proxy, and agent functionality."""

from __future__ import annotations

import asyncio
import json
import structlog
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException

from proxym.config import get_settings

logger = structlog.get_logger()

router = APIRouter(prefix="/tests", tags=["diagnostics"])

# Internal port where uvicorn listens inside container (always 4000)
_INTERNAL_PORT = 4000


async def _check_vscode_status() -> dict[str, Any]:
    """Check if VS Code Web is running and accessible."""
    settings = get_settings()
    # Use internal docker network name or localhost
    vscode_url = f"http://proxym-vscode:{settings.vscode_port}"
    public_url = f"http://localhost:{settings.vscode_port}"
    
    result = {
        "service": "vscode",
        "url": public_url,
        "internal_url": vscode_url,
        "reachable": False,
        "password_configured": bool(settings.vscode_password),
        "password": settings.vscode_password if settings.vscode_password else None,
        "details": {},
    }
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(vscode_url, follow_redirects=True)
            result["reachable"] = response.status_code < 500
            result["details"]["status_code"] = response.status_code
            result["details"]["has_login_form"] = "password" in response.text.lower() or response.status_code == 401
    except Exception as e:
        result["details"]["error"] = str(e)
    
    return result


async def _check_llm_proxy() -> dict[str, Any]:
    """Check LLM proxy connectivity and available models."""
    settings = get_settings()
    # Use localhost since we're inside the proxy container
    proxy_url = f"http://127.0.0.1:{_INTERNAL_PORT}"
    public_url = settings.default_proxy_url or f"http://127.0.0.1:{settings.port}"
    api_key = settings.master_key
    
    result = {
        "service": "llm_proxy",
        "url": public_url,
        "internal_url": proxy_url,
        "reachable": False,
        "models_available": 0,
        "details": {},
    }
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            # Health check
            health_resp = await client.get(f"{proxy_url}/health")
            result["reachable"] = health_resp.status_code == 200
            result["details"]["health"] = health_resp.json() if health_resp.status_code == 200 else None
            
            # Models list
            headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
            models_resp = await client.get(f"{proxy_url}/v1/models", headers=headers)
            if models_resp.status_code == 200:
                models_data = models_resp.json()
                result["models_available"] = len(models_data.get("data", []))
                result["details"]["aliases"] = [m for m in models_data.get("data", []) if m.get("is_alias")]
    except Exception as e:
        result["details"]["error"] = str(e)
    
    return result


async def _check_roo_cline_config() -> dict[str, Any]:
    """Check if Roo Code is configured in VS Code settings."""
    settings = get_settings()
    vscode_user_dir = Path.home() / ".local" / "share" / "code-server" / "User"
    settings_file = vscode_user_dir / "settings.json"
    
    result = {
        "service": "roo_cline",
        "settings_file_exists": False,
        "configured": False,
        "api_provider": None,
        "base_url": None,
        "details": {},
    }
    
    # Check container path (when running inside docker)
    container_settings = Path("/home/coder/.local/share/code-server/User/settings.json")
    if container_settings.exists():
        settings_file = container_settings
    
    if settings_file.exists():
        result["settings_file_exists"] = True
        try:
            data = json.loads(settings_file.read_text())
            result["api_provider"] = data.get("roo-cline.apiProvider")
            result["base_url"] = data.get("roo-cline.openAiBaseUrl")
            result["configured"] = (
                result["api_provider"] == "openai" and 
                result["base_url"] and 
                settings.default_proxy_url in result["base_url"]
            )
            result["details"]["model_id"] = data.get("roo-cline.openAiModelId")
            result["details"]["custom_modes_count"] = len(data.get("roo-cline.customModes", []))
        except Exception as e:
            result["details"]["error"] = str(e)
    
    return result


async def _test_agent_completion() -> dict[str, Any]:
    """Test a simple completion through the proxy to verify agent functionality."""
    settings = get_settings()
    # Use localhost since we're inside the proxy container
    proxy_url = f"http://127.0.0.1:{_INTERNAL_PORT}"
    api_key = settings.master_key
    
    result = {
        "service": "agent_test",
        "test_type": "simple_completion",
        "success": False,
        "response_time_ms": 0,
        "details": {},
    }
    
    if not settings.available_providers():
        result["details"]["skipped"] = "No LLM providers configured"
        return result
    
    try:
        import time
        start = time.time()
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            
            # Use a simple/cheap model for testing
            test_model = "cheap"  # alias for Haiku or similar
            
            payload = {
                "model": test_model,
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant. Reply with only: OK"},
                    {"role": "user", "content": "Say OK"}
                ],
                "max_tokens": 10,
            }
            
            response = await client.post(
                f"{proxy_url}/v1/chat/completions",
                headers=headers,
                json=payload
            )
            
            result["response_time_ms"] = round((time.time() - start) * 1000, 2)
            
            if response.status_code == 200:
                data = response.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                result["success"] = "OK" in content.upper() or len(content) > 0
                result["details"]["response"] = content[:100]
                result["details"]["model_used"] = data.get("model")
            else:
                result["details"]["error"] = f"HTTP {response.status_code}: {response.text[:200]}"
                
    except Exception as e:
        result["details"]["error"] = str(e)
    
    return result


@router.get("/status")
async def run_all_tests():
    """Run all diagnostic tests and return comprehensive status."""
    tests = [
        _check_vscode_status(),
        _check_llm_proxy(),
        _check_roo_cline_config(),
        _test_agent_completion(),
    ]
    
    results = await asyncio.gather(*tests, return_exceptions=True)
    
    # Convert exceptions to error results
    processed_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            test_names = ["vscode", "llm_proxy", "roo_cline", "agent_test"]
            processed_results.append({
                "service": test_names[i],
                "error": str(result),
                "status": "error"
            })
        else:
            processed_results.append(result)
    
    # Overall status
    all_healthy = all(
        r.get("reachable", r.get("configured", r.get("success", False)))
        for r in processed_results
    )
    
    return {
        "overall_status": "healthy" if all_healthy else "degraded",
        "tests": processed_results,
        "timestamp": asyncio.get_event_loop().time(),
    }


@router.get("/vscode")
async def test_vscode():
    """Test VS Code Web connectivity."""
    return await _check_vscode_status()


@router.get("/proxy")
async def test_proxy():
    """Test LLM proxy connectivity."""
    return await _check_llm_proxy()


@router.get("/roo")
async def test_roo():
    """Test Roo Code configuration."""
    return await _check_roo_cline_config()


@router.get("/agent")
async def test_agent():
    """Test agent with a simple completion."""
    return await _test_agent_completion()
