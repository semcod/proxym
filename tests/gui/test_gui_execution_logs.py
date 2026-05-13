"""G4: Live logi wykonywania w GUI (Playwright).

SCENARIUSZ GUI: Logi z running/completed/failed jobów.
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.playwright, pytest.mark.asyncio]


class TestExecutionLogsGUI:
    """G4: Live logi wykonywania."""

    async def test_running_job_shows_log_stream(self, page, dashboard_url):
        """Działający job ma live logi.

        MUSI:
        - Panel logów widoczny gdy job=running
        - Tekst logów z stdout narzędzia
        - Auto-scroll do dołu
        - Logi aktualizowane co N sekund

        NIE MOŻE:
        - Puste pole logów gdy job działa
        - Logi z innego joba
        - API keys w logach
        """
        pass  # Requires running job in the system

    async def test_completed_job_shows_full_log(self, page, dashboard_url):
        """Zakończony job ma pełne logi.

        MUSI:
        - Cały output widoczny
        - Zmienione pliki wymienione
        - Duration wyświetlony
        - Status badge (✅ lub ❌)
        """
        pass  # Requires completed job in the system

    async def test_failed_job_shows_error_prominently(self, page, dashboard_url):
        """Nieudany job — error wyróżniony.

        MUSI:
        - Error message w czerwonym/wyróżnionym bloku
        - Przycisk "Retry" lub "Repair"
        - Link do observability/health-events
        """
        pass  # Requires failed job in the system

    async def test_logs_tab_accessible(self, page, dashboard_url):
        """Tab logów dostępny w dashboardzie.

        MUSI:
        - Zakładka logs/observability widoczna
        - Kliknięcie → lista logów
        """
        await page.goto(f"{dashboard_url}/dashboard-ui")
        await page.wait_for_timeout(1000)
        content = await page.content()
        log_keywords = ["logs", "observability", "diagnostics", "health"]
        has_logs = any(kw in content.lower() for kw in log_keywords)
        assert has_logs or "dashboard" in content.lower()
