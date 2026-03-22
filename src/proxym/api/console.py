"""Console & routing endpoints: routing test, Ollama status, VM console (noVNC).

Endpoints:
  GET  /api/v1/routing/test       — test all model aliases against live providers
  GET  /api/v1/routing/ollama     — Ollama connectivity + available models
  GET  /api/v1/vms/{vm_id}/console — noVNC URL for a running VM
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx
import structlog
from fastapi import APIRouter, HTTPException

from proxym.config import get_settings

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1", tags=["console"])

# ── Routing test ─────────────────────────────────────────────


async def _test_alias(alias: str, model: str, api_key: str, proxy_url: str) -> dict[str, Any]:
    """Send a minimal completion to test one model alias."""
    result: dict[str, Any] = {
        "alias": alias,
        "model": model,
        "status": "unknown",
        "latency_ms": 0,
    }

    # Determine provider from model name
    if "/" in model:
        provider = model.split("/")[0]
    elif model.startswith("claude"):
        provider = "anthropic"
    else:
        provider = "unknown"
    if provider == "gemini":
        provider = "google"
    result["provider"] = provider

    # Check if provider has a key
    settings = get_settings()
    providers = settings.available_providers()
    if provider not in providers and provider != "unknown":
        result["status"] = "no_key"
        return result

    # For ollama, check connectivity first
    if provider == "ollama":
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{settings.ollama_base_url}/api/tags")
                if r.status_code != 200:
                    result["status"] = "unreachable"
                    result["ollama_status"] = "not_running"
                    return result
        except Exception:
            result["status"] = "unreachable"
            result["ollama_status"] = "not_running"
            return result

    # Try a real completion
    start = time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{proxy_url}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": alias,
                    "messages": [{"role": "user", "content": "Say OK"}],
                    "max_tokens": 5,
                    "temperature": 0,
                },
            )
            result["latency_ms"] = round((time.monotonic() - start) * 1000)

            if r.status_code == 200:
                data = r.json()
                result["status"] = "ok"
                result["model_used"] = data.get("model", model)
            else:
                result["status"] = "error"
                result["error"] = f"HTTP {r.status_code}"
    except httpx.TimeoutException:
        result["status"] = "timeout"
        result["latency_ms"] = round((time.monotonic() - start) * 1000)
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)

    return result


@router.get("/routing/test")
async def routing_test():
    """Test all model aliases against live providers. Returns per-alias status."""
    settings = get_settings()
    proxy_url = f"http://127.0.0.1:{settings.port}"
    api_key = settings.master_key

    tasks = [
        _test_alias(alias, model, api_key, proxy_url)
        for alias, model in settings.model_aliases.items()
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    routing = {}
    for r in results:
        if isinstance(r, Exception):
            routing["error"] = {"status": "error", "error": str(r)}
        else:
            routing[r["alias"]] = r

    ok_count = sum(1 for r in routing.values() if isinstance(r, dict) and r.get("status") == "ok")
    return {
        "routing": routing,
        "summary": {
            "total": len(settings.model_aliases),
            "ok": ok_count,
            "failed": len(settings.model_aliases) - ok_count,
        },
    }


# ── Ollama status ────────────────────────────────────────────


@router.get("/routing/ollama")
async def ollama_status():
    """Check Ollama connectivity and list available local models."""
    settings = get_settings()
    base_url = settings.ollama_base_url
    result: dict[str, Any] = {
        "ollama_url": base_url,
        "reachable": False,
        "models": [],
        "total_models": 0,
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{base_url}/api/tags")
            if r.status_code == 200:
                result["reachable"] = True
                data = r.json()
                models = data.get("models", [])
                result["models"] = [
                    {
                        "name": m.get("name"),
                        "size_gb": round(m.get("size", 0) / 1e9, 1),
                        "modified": m.get("modified_at"),
                        "family": m.get("details", {}).get("family"),
                        "parameters": m.get("details", {}).get("parameter_size"),
                    }
                    for m in models
                ]
                result["total_models"] = len(models)
            else:
                result["error"] = f"HTTP {r.status_code}"
    except httpx.ConnectError:
        result["error"] = "Connection refused — is Ollama running?"
    except Exception as e:
        result["error"] = str(e)

    # Check if the configured local alias model is available
    local_model = settings.model_aliases.get("local", "")
    if local_model.startswith("ollama/"):
        model_name = local_model.split("/", 1)[1]
        result["configured_model"] = model_name
        result["configured_model_available"] = any(
            m["name"] == model_name or m["name"].startswith(model_name.split(":")[0])
            for m in result["models"]
        )

    return result


# ── VM Console (noVNC) ───────────────────────────────────────


@router.get("/vms/{vm_id}/console")
async def vm_console(vm_id: str):
    """Return noVNC connection URL for a running VM.

    Requires:
      - VM to be running with VNC/SPICE graphics
      - websockify bridge on port 6900
      - noVNC static files at /static/novnc/
    """
    # Import here to avoid circular import at module level
    from proxym.dashboard import _vms

    vms = _vms()
    vm = vms.vms.get(vm_id)
    if not vm:
        raise HTTPException(404, f"VM '{vm_id}' not found")

    if vm.state.value != "running":
        raise HTTPException(409, f"VM '{vm_id}' is {vm.state.value}, not running. Start it first.")

    # Determine VNC port (default 5900 + display offset)
    vnc_port = 5900  # base port
    websockify_port = 6900

    return {
        "type": "novnc",
        "vm_id": vm_id,
        "vm_name": vm.name,
        "vnc_port": vnc_port,
        "websockify_port": websockify_port,
        "novnc_url": f"/static/novnc/vnc.html?host=localhost&port={websockify_port}&autoconnect=true&resize=scale",
        "websocket_url": f"ws://localhost:{websockify_port}/websockify",
        "instructions": {
            "setup": [
                "pip install websockify",
                "git clone https://github.com/novnc/noVNC static/novnc",
                f"websockify --web static/novnc {websockify_port} localhost:{vnc_port}",
            ],
            "docker": f"docker compose --profile novnc up -d",
        },
    }
