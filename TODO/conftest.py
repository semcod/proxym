# tests/vscode/conftest.py
"""
Konfiguracja pytest dla testów VS Code Web.
Uruchamia proxym i VS Code jako usługi Docker przed testami.
"""

from __future__ import annotations

import os
import subprocess
import time

import httpx
import pytest


PROXYM_URL      = os.getenv("PROXYM_URL",      "http://localhost:4000")
PROXYM_KEY      = os.getenv("PROXYM_KEY",      "sk-proxym-changeme")
VSCODE_URL      = os.getenv("VSCODE_URL",      "http://localhost:8080")
START_SERVICES  = os.getenv("START_SERVICES",  "false").lower() == "true"


def _wait_for_service(url: str, timeout: int = 60, name: str = "service") -> bool:
    """Czekaj aż serwis będzie dostępny."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=2.0)
            if r.status_code < 500:
                print(f"✅ {name} ready at {url}")
                return True
        except Exception:
            pass
        time.sleep(1)
    return False


def pytest_configure(config):
    """Rejestruj markery."""
    config.addinivalue_line("markers", "live: testy wymagające działających usług Docker")
    config.addinivalue_line("markers", "slow: testy wolne (> 10s)")
    config.addinivalue_line("markers", "agent: testy agenta Roo Code")


@pytest.fixture(scope="session", autouse=True)
def ensure_services():
    """
    Upewnij się że proxym i VS Code działają.
    Jeśli START_SERVICES=true, uruchom docker compose.
    """
    if START_SERVICES:
        print("\n🚀 Uruchamianie usług Docker...")
        result = subprocess.run(
            ["docker", "compose", "up", "-d", "proxym", "vscode"],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            pytest.exit(f"docker compose up failed:\n{result.stderr}")

    # Sprawdź proxym
    proxym_ok = _wait_for_service(f"{PROXYM_URL}/health", timeout=30, name="proxym")
    if not proxym_ok:
        pytest.exit(
            f"proxym niedostępny na {PROXYM_URL}\n"
            "Uruchom: docker compose up -d proxym\n"
            "lub: PROXYM_URL=http://... pytest ..."
        )

    # Sprawdź VS Code (opcjonalnie – niektóre testy mogą być unit-only)
    vscode_ok = _wait_for_service(VSCODE_URL, timeout=30, name="VS Code Web")
    if not vscode_ok:
        print(f"⚠️  VS Code Web niedostępny na {VSCODE_URL} – testy GUI będą pominięte")

    yield

    # Teardown: nic nie robimy (usługi zostają uruchomione)
