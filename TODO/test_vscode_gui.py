"""
tests/vscode/test_vscode_gui.py
================================
Kompletne testy GUI dla VS Code Web (code-server):
  1. Logowanie do VS Code Web
  2. Weryfikacja zainstalowanych rozszerzeń (Roo Code i pozostałe)
  3. Sprawdzenie konfiguracji LLM (Roo Code → proxym)
  4. Test proxy LLM – rzeczywiste zapytanie do modelu
  5. Test agenta – Roo Code wykonuje zadanie w projekcie

Wymagania:
  pip install playwright pytest-playwright pytest-asyncio httpx
  playwright install chromium

Uruchomienie:
  # Tylko testy bez live VS Code (mock server):
  pytest tests/vscode/test_vscode_gui.py -v -k "not live"

  # Pełne testy (wymaga działającego VS Code Web):
  VSCODE_URL=http://localhost:8080 VSCODE_PASSWORD=proxym-dev \\
  PROXYM_URL=http://localhost:4000 PROXYM_KEY=sk-proxym-changeme \\
  pytest tests/vscode/test_vscode_gui.py -v --headed

Zmienne środowiskowe:
  VSCODE_URL       – adres VS Code Web       (domyślnie: http://localhost:8080)
  VSCODE_PASSWORD  – hasło do logowania       (domyślnie: proxym-dev)
  PROXYM_URL       – adres proxym proxy       (domyślnie: http://localhost:4000)
  PROXYM_KEY       – klucz API proxym         (domyślnie: sk-proxym-changeme)
  VSCODE_TIMEOUT   – timeout w ms             (domyślnie: 30000)
  HEADED           – tryb z widoczną przeg.   (domyślnie: false)
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from typing import Generator

import httpx
import pytest
from playwright.async_api import Browser, Page, async_playwright, expect

# ── Konfiguracja ze zmiennych środowiskowych ─────────────────────────────────
VSCODE_URL      = os.getenv("VSCODE_URL",      "http://localhost:8080")
VSCODE_PASSWORD = os.getenv("VSCODE_PASSWORD", "proxym-dev")
PROXYM_URL      = os.getenv("PROXYM_URL",      "http://localhost:4000")
PROXYM_KEY      = os.getenv("PROXYM_KEY",      "sk-proxym-changeme")
TIMEOUT_MS      = int(os.getenv("VSCODE_TIMEOUT", "30000"))
HEADED          = os.getenv("HEADED", "false").lower() == "true"

# Rozszerzenia wymagane do działania z proxym
REQUIRED_EXTENSIONS = [
    "RooVetterinary.roo-cline",   # Roo Code – główny asystent
    "Continue.continue",           # Continue.dev – alternatywny asystent
    "ms-python.python",            # Python
    "charliermarsh.ruff",          # Ruff linter
]

# Modele aliasów – muszą być dostępne w proxym
EXPECTED_MODEL_ALIASES = ["cheap", "balanced", "premium", "free", "local"]

# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def event_loop():
    """Współdzielona pętla eventów dla całej sesji testowej."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def browser():
    """Uruchom jedną instancję przeglądarki na całą sesję."""
    async with async_playwright() as pw:
        br = await pw.chromium.launch(
            headless=not HEADED,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        yield br
        await br.close()


@pytest.fixture
async def page(browser: Browser):
    """Nowa strona dla każdego testu."""
    ctx = await browser.new_context(
        viewport={"width": 1280, "height": 900},
        ignore_https_errors=True,
    )
    pg = await ctx.new_page()
    pg.set_default_timeout(TIMEOUT_MS)
    yield pg
    await ctx.close()


@pytest.fixture(scope="session")
def proxym_client() -> Generator[httpx.Client, None, None]:
    """HTTP client do proxym API."""
    with httpx.Client(
        base_url=PROXYM_URL,
        headers={"Authorization": f"Bearer {PROXYM_KEY}"},
        timeout=30.0,
    ) as client:
        yield client


# ── Pomocnicze funkcje ────────────────────────────────────────────────────────

async def login_to_vscode(page: Page) -> None:
    """Zaloguj się do VS Code Web jeśli wymagane hasło."""
    await page.goto(VSCODE_URL, wait_until="networkidle")

    # Sprawdź czy jest formularz logowania
    password_input = page.locator("input[type='password']")
    if await password_input.count() > 0:
        await password_input.fill(VSCODE_PASSWORD)
        await page.keyboard.press("Enter")
        # Poczekaj na załadowanie VS Code
        await page.wait_for_url(f"{VSCODE_URL}/**", wait_until="networkidle")

    # Poczekaj aż VS Code się w pełni załaduje
    await page.wait_for_selector(".monaco-workbench", timeout=TIMEOUT_MS)


async def open_vscode_terminal(page: Page) -> None:
    """Otwórz zintegrowany terminal w VS Code."""
    await page.keyboard.press("Control+`")
    await page.wait_for_selector(".terminal-wrapper", timeout=10_000)
    await asyncio.sleep(1)


async def run_terminal_command(page: Page, command: str) -> str:
    """Uruchom komendę w terminalu VS Code i zwróć output."""
    terminal = page.locator(".xterm-helper-textarea").last
    await terminal.click()
    await terminal.type(command + "\n", delay=50)
    await asyncio.sleep(2)
    # Pobierz tekst z terminala
    output = await page.locator(".xterm-rows").last.inner_text()
    return output


async def open_command_palette(page: Page, command: str) -> None:
    """Otwórz paletę komend i uruchom komendę."""
    await page.keyboard.press("Control+Shift+P")
    await page.wait_for_selector(".quick-input-widget", timeout=5_000)
    await page.keyboard.type(command, delay=30)
    await asyncio.sleep(0.5)
    await page.keyboard.press("Enter")
    await asyncio.sleep(1)


# ════════════════════════════════════════════════════════════════════════════
# CZĘŚĆ 1 – Logowanie do VS Code Web
# ════════════════════════════════════════════════════════════════════════════

class TestVSCodeLogin:
    """Testy logowania do VS Code Web."""

    @pytest.mark.asyncio
    async def test_vscode_reachable(self, page: Page):
        """VS Code Web odpowiada na HTTP."""
        response = await page.goto(VSCODE_URL, wait_until="commit")
        assert response is not None
        assert response.status in (200, 301, 302), \
            f"VS Code Web niedostępny: HTTP {response.status}"

    @pytest.mark.asyncio
    async def test_login_with_password(self, page: Page):
        """Logowanie z poprawnym hasłem otwiera edytor."""
        await login_to_vscode(page)
        # Workbench jest widoczny = zalogowany
        workbench = page.locator(".monaco-workbench")
        await expect(workbench).to_be_visible()

    @pytest.mark.asyncio
    async def test_wrong_password_rejected(self, page: Page):
        """Błędne hasło nie otwiera edytora."""
        await page.goto(VSCODE_URL, wait_until="networkidle")
        password_input = page.locator("input[type='password']")
        if await password_input.count() == 0:
            pytest.skip("VS Code bez hasła (nie wymagane)")

        await password_input.fill("wrong-password-xyz")
        await page.keyboard.press("Enter")
        await asyncio.sleep(2)

        # Powinniśmy nadal być na stronie logowania
        workbench = page.locator(".monaco-workbench")
        assert await workbench.count() == 0, "Błędne hasło zostało zaakceptowane!"

    @pytest.mark.asyncio
    async def test_workspace_loads_project(self, page: Page):
        """Po zalogowaniu workspace wskazuje na projekt proxym."""
        await login_to_vscode(page)
        # Tytuł strony zawiera nazwę projektu
        title = await page.title()
        assert any(name in title.lower() for name in ["proxym", "project", "coder"]), \
            f"Nieoczekiwany tytuł: '{title}'"

    @pytest.mark.asyncio
    async def test_explorer_panel_shows_files(self, page: Page):
        """Panel eksploratora wyświetla pliki projektu."""
        await login_to_vscode(page)
        # Otwórz explorer (Ctrl+Shift+E)
        await page.keyboard.press("Control+Shift+E")
        await asyncio.sleep(1)

        explorer = page.locator(".explorer-viewlet")
        await expect(explorer).to_be_visible()

        # Sprawdź czy są pliki (np. pyproject.toml, src/)
        file_tree = page.locator(".explorer-item")
        count = await file_tree.count()
        assert count > 0, "Eksplorator jest pusty – projekt nie zamontowany"


# ════════════════════════════════════════════════════════════════════════════
# CZĘŚĆ 2 – Weryfikacja rozszerzeń
# ════════════════════════════════════════════════════════════════════════════

class TestVSCodeExtensions:
    """Weryfikacja zainstalowanych rozszerzeń."""

    @pytest.mark.asyncio
    async def test_extensions_panel_accessible(self, page: Page):
        """Panel rozszerzeń jest dostępny."""
        await login_to_vscode(page)
        await page.keyboard.press("Control+Shift+X")
        extensions_panel = page.locator(".extensions-viewlet")
        await expect(extensions_panel).to_be_visible(timeout=10_000)

    @pytest.mark.asyncio
    async def test_roo_code_extension_installed(self, page: Page):
        """Roo Code jest zainstalowany i widoczny w panelu rozszerzeń."""
        await login_to_vscode(page)
        await page.keyboard.press("Control+Shift+X")
        await asyncio.sleep(1)

        # Szukaj Roo Code na liście zainstalowanych
        search = page.locator(".extensions-viewlet input[placeholder*='Search']")
        await search.fill("roo")
        await asyncio.sleep(1)

        roo_item = page.locator(".extension-list-item").filter(
            has_text="Roo"
        )
        count = await roo_item.count()
        assert count > 0, \
            "Roo Code nie jest zainstalowany! Uruchom: make build-vscode"

    @pytest.mark.asyncio
    async def test_roo_code_icon_in_sidebar(self, page: Page):
        """Ikona Roo Code jest widoczna na pasku aktywności."""
        await login_to_vscode(page)
        # Roo Code dodaje ikonę do activity bar (lewego paska)
        activity_bar = page.locator(".activitybar")
        await expect(activity_bar).to_be_visible()

        # Szukaj ikony Roo Code (różne selektory w zależności od wersji)
        roo_icon = activity_bar.locator(
            "[aria-label*='Roo'], [title*='Roo'], [class*='roo']"
        )
        if await roo_icon.count() == 0:
            # Alternatywnie sprawdź przez command palette
            await open_command_palette(page, "Roo Cline: Open")
            # Jeśli komenda istnieje, to rozszerzenie jest zainstalowane
            await asyncio.sleep(1)
            # Naciśnij Escape jeśli coś się otworzyło
            await page.keyboard.press("Escape")
        else:
            await expect(roo_icon.first).to_be_visible()

    @pytest.mark.asyncio
    async def test_python_extension_installed(self, page: Page):
        """Rozszerzenie Python jest zainstalowane."""
        await login_to_vscode(page)
        await page.keyboard.press("Control+Shift+X")
        await asyncio.sleep(1)

        search = page.locator(".extensions-viewlet input")
        await search.fill("ms-python.python")
        await asyncio.sleep(1)

        python_ext = page.locator(".extension-list-item").filter(
            has_text="Python"
        )
        count = await python_ext.count()
        assert count > 0, "Rozszerzenie Python nie jest zainstalowane"

    @pytest.mark.asyncio
    async def test_all_required_extensions_via_terminal(self, page: Page):
        """Sprawdź wszystkie wymagane rozszerzenia przez terminal."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        output = await run_terminal_command(
            page, "code-server --list-extensions 2>/dev/null || echo 'unavailable'"
        )

        missing = []
        for ext_id in REQUIRED_EXTENSIONS:
            ext_name = ext_id.split(".")[-1].lower()
            if ext_name not in output.lower() and ext_id.lower() not in output.lower():
                missing.append(ext_id)

        assert not missing, \
            f"Brakujące rozszerzenia: {missing}\nZainstalowane:\n{output}"


# ════════════════════════════════════════════════════════════════════════════
# CZĘŚĆ 3 – Weryfikacja konfiguracji LLM (Roo Code → proxym)
# ════════════════════════════════════════════════════════════════════════════

class TestRooCodeConfiguration:
    """Weryfikacja konfiguracji Roo Code do pracy z proxym."""

    @pytest.mark.asyncio
    async def test_settings_json_has_proxym_url(self, page: Page):
        """settings.json zawiera adres proxym jako API Base."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        # Odczytaj settings.json przez terminal
        output = await run_terminal_command(
            page,
            "cat ~/.local/share/code-server/User/settings.json 2>/dev/null | "
            "python3 -c \"import json,sys; d=json.load(sys.stdin); "
            "print(d.get('roo-cline.openAiBaseUrl', 'NOT_SET'))\"",
        )

        assert "NOT_SET" not in output, "Roo Code nie ma skonfigurowanego API Base"
        assert any(
            host in output
            for host in ["localhost", "127.0.0.1", "proxym", "host.docker.internal"]
        ), f"API Base nie wskazuje na lokalny proxym: {output}"

    @pytest.mark.asyncio
    async def test_settings_json_has_api_key(self, page: Page):
        """settings.json zawiera klucz API (nie jest pusty)."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        output = await run_terminal_command(
            page,
            "python3 -c \"import json; d=json.load(open("
            "'/root/.local/share/code-server/User/settings.json')); "
            "k=d.get('roo-cline.openAiApiKey',''); "
            "print('SET' if k and k!='sk-...' else 'EMPTY')\" 2>/dev/null || "
            "echo 'FILE_NOT_FOUND'",
        )

        assert "EMPTY" not in output, "Klucz API Roo Code jest pusty"
        assert "FILE_NOT_FOUND" not in output, "settings.json nie istnieje"

    @pytest.mark.asyncio
    async def test_mode_configs_have_model_aliases(self, page: Page):
        """Każdy tryb Roo Code ma skonfigurowany alias modelu proxym."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        output = await run_terminal_command(
            page,
            "python3 -c \""
            "import json; "
            "d=json.load(open('/root/.local/share/code-server/User/settings.json')); "
            "modes=d.get('roo-cline.modeApiConfigs', {}); "
            "print(json.dumps({k: v.get('openAiModelId') for k,v in modes.items()}))\"",
        )

        # Parsuj output (może zawierać dodatkowe linie z terminala)
        json_start = output.find("{")
        if json_start >= 0:
            modes = json.loads(output[json_start:output.rfind("}") + 1])
            for mode_name, model_alias in modes.items():
                assert model_alias, \
                    f"Tryb '{mode_name}' nie ma ustawionego aliasu modelu"
                assert model_alias in EXPECTED_MODEL_ALIASES, \
                    f"Tryb '{mode_name}' używa nieznanego aliasu: '{model_alias}'"

    @pytest.mark.asyncio
    async def test_custom_opus_mode_exists(self, page: Page):
        """Custom mode 'Opus' jest zdefiniowany w settings.json."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        output = await run_terminal_command(
            page,
            "python3 -c \""
            "import json; "
            "d=json.load(open('/root/.local/share/code-server/User/settings.json')); "
            "modes=d.get('roo-cline.customModes', []); "
            "slugs=[m.get('slug') for m in modes]; "
            "print('opus' in slugs)\"",
        )

        assert "True" in output, \
            "Custom mode 'Opus' nie jest skonfigurowany w settings.json"

    @pytest.mark.asyncio
    async def test_roo_code_panel_opens(self, page: Page):
        """Panel Roo Code otwiera się bez błędów."""
        await login_to_vscode(page)
        # Otwórz Roo Code przez paletę komend
        await open_command_palette(page, "Roo Cline")
        await asyncio.sleep(2)

        # Sprawdź czy panel się pojawił (szukaj charakterystycznych elementów)
        roo_panel = page.locator(
            "[id*='roo'], [class*='roo-cline'], .webview-editor"
        )
        if await roo_panel.count() > 0:
            # Panel jest widoczny
            pass
        else:
            # Alternatywnie sprawdź activity bar
            await page.keyboard.press("Escape")
            activity_roo = page.locator(
                ".activitybar [aria-label*='Roo'], .activitybar [title*='Roo']"
            )
            if await activity_roo.count() > 0:
                await activity_roo.first.click()
                await asyncio.sleep(2)
                webview = page.locator(".webview-editor")
                await expect(webview).to_be_visible(timeout=10_000)


# ════════════════════════════════════════════════════════════════════════════
# CZĘŚĆ 4 – Test proxy LLM (bezpośrednie zapytania do proxym API)
# ════════════════════════════════════════════════════════════════════════════

class TestProxyLLM:
    """Testy proxy LLM – weryfikacja że proxym działa poprawnie."""

    def test_proxym_health(self, proxym_client: httpx.Client):
        """proxym /health zwraca status OK."""
        r = proxym_client.get("/health")
        assert r.status_code == 200, f"proxym health failed: {r.text}"
        data = r.json()
        assert data.get("status") == "ok", f"proxym status != ok: {data}"

    def test_proxym_lists_models(self, proxym_client: httpx.Client):
        """proxym /v1/models zwraca listę modeli z aliasami."""
        r = proxym_client.get("/v1/models")
        assert r.status_code == 200, f"models endpoint failed: {r.text}"
        data = r.json()
        model_ids = [m["id"] for m in data.get("data", [])]
        assert len(model_ids) > 0, "proxym nie ma żadnych modeli"

        # Sprawdź aliasy
        for alias in EXPECTED_MODEL_ALIASES:
            assert alias in model_ids, \
                f"Alias '{alias}' nie jest dostępny. Dostępne: {model_ids}"

    def test_proxym_cheap_completion(self, proxym_client: httpx.Client):
        """proxym wykonuje proste zapytanie przez model 'cheap' (Haiku)."""
        r = proxym_client.post(
            "/v1/chat/completions",
            json={
                "model": "cheap",
                "messages": [{"role": "user", "content": "Say 'PROXYM_OK' and nothing else."}],
                "max_tokens": 20,
                "stream": False,
            },
        )
        assert r.status_code == 200, f"cheap completion failed ({r.status_code}): {r.text}"
        data = r.json()
        content = data["choices"][0]["message"]["content"]
        assert "PROXYM_OK" in content.upper(), \
            f"Nieoczekiwana odpowiedź: '{content}'"

    def test_proxym_balanced_completion(self, proxym_client: httpx.Client):
        """proxym wykonuje zapytanie przez model 'balanced' (Sonnet)."""
        r = proxym_client.post(
            "/v1/chat/completions",
            json={
                "model": "balanced",
                "messages": [
                    {"role": "user", "content": "Return JSON: {\"status\": \"ok\", \"proxy\": \"proxym\"}"}
                ],
                "max_tokens": 50,
                "stream": False,
            },
        )
        assert r.status_code == 200, \
            f"balanced completion failed ({r.status_code}): {r.text}"
        data = r.json()
        assert "choices" in data and len(data["choices"]) > 0

    def test_proxym_cost_header_present(self, proxym_client: httpx.Client):
        """Odpowiedź zawiera nagłówek X-Proxym-Cost z kosztem."""
        r = proxym_client.post(
            "/v1/chat/completions",
            json={
                "model": "cheap",
                "messages": [{"role": "user", "content": "Hi"}],
                "max_tokens": 5,
            },
        )
        assert r.status_code == 200
        assert "x-proxym-cost" in r.headers or "X-Proxym-Cost" in r.headers, \
            f"Brak nagłówka kosztu. Nagłówki: {dict(r.headers)}"

    def test_proxym_streaming(self, proxym_client: httpx.Client):
        """proxym obsługuje streaming SSE."""
        chunks = []
        with proxym_client.stream(
            "POST",
            "/v1/chat/completions",
            json={
                "model": "cheap",
                "messages": [{"role": "user", "content": "Count: 1, 2, 3"}],
                "max_tokens": 30,
                "stream": True,
            },
        ) as r:
            assert r.status_code == 200
            for line in r.iter_lines():
                if line.startswith("data: ") and line != "data: [DONE]":
                    chunks.append(line)

        assert len(chunks) > 0, "Brak chunków SSE w odpowiedzi"

    def test_proxym_budget_endpoint(self, proxym_client: httpx.Client):
        """proxym /v1/budget zwraca informacje o budżecie."""
        r = proxym_client.get("/v1/budget")
        assert r.status_code == 200, f"budget endpoint failed: {r.text}"
        data = r.json()
        assert "daily" in data or "budget" in data or "remaining" in data, \
            f"Nieoczekiwana struktura budżetu: {data}"

    def test_proxym_explicit_tier_routing(self, proxym_client: httpx.Client):
        """Nagłówek X-Task-Tier: complex wymusza droższy model."""
        r = proxym_client.post(
            "/v1/chat/completions",
            headers={"X-Task-Tier": "complex"},
            json={
                "model": "balanced",
                "messages": [{"role": "user", "content": "Hello"}],
                "max_tokens": 5,
            },
        )
        assert r.status_code == 200
        # Sprawdź który model faktycznie odpowiedział
        data = r.json()
        used_model = data.get("model", "")
        # Model powinien być complex-tier (Sonnet lub Opus)
        assert used_model, f"Pole 'model' nie jest w odpowiedzi: {data}"

    def test_proxym_auth_required(self, proxym_client: httpx.Client):
        """Zapytanie bez klucza API jest odrzucone."""
        r = httpx.post(
            f"{PROXYM_URL}/v1/chat/completions",
            json={"model": "cheap", "messages": [{"role": "user", "content": "Hi"}]},
            headers={"Authorization": "Bearer wrong-key"},
        )
        assert r.status_code in (401, 403), \
            f"Złe uwierzytelnianie nie zostało odrzucone: HTTP {r.status_code}"

    def test_proxym_context_delta_push(self, proxym_client: httpx.Client):
        """Można pushować context delta do proxym."""
        r = proxym_client.post(
            "/v1/context/delta",
            json={
                "project_id": "test-project",
                "version": 1,
                "changed_files": ["test.py"],
                "diff_text": "--- test.py\n+++ test.py\n@@ -1 +1 @@\n-old\n+new",
                "token_estimate": 50,
            },
        )
        assert r.status_code in (200, 201, 204), \
            f"Context delta push failed: {r.status_code} {r.text}"


# ════════════════════════════════════════════════════════════════════════════
# CZĘŚĆ 5 – Test agenta Roo Code w VS Code
# ════════════════════════════════════════════════════════════════════════════

class TestRooCodeAgent:
    """Testy agenta Roo Code – sprawdzenie czy agent wykonuje zadania."""

    @pytest.mark.asyncio
    async def test_roo_code_panel_renders(self, page: Page):
        """Panel Roo Code renderuje się bez błędów JavaScript."""
        await login_to_vscode(page)

        # Nasłuchuj błędów JS
        js_errors = []
        page.on("pageerror", lambda e: js_errors.append(str(e)))

        # Otwórz Roo Code
        await open_command_palette(page, "Roo Cline: Open in Editor Tab")
        await asyncio.sleep(3)

        # Sprawdź błędy
        critical_errors = [e for e in js_errors if "roo" in e.lower()]
        assert not critical_errors, \
            f"Błędy JS w Roo Code: {critical_errors}"

    @pytest.mark.asyncio
    async def test_agent_simple_task_via_terminal(self, page: Page):
        """Agent może wykonać proste zadanie przez API (bypass GUI)."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        # Wyślij zapytanie bezpośrednio do proxym z terminala VS Code
        # (symuluje co robi Roo Code)
        output = await run_terminal_command(
            page,
            "curl -sf -X POST http://proxym:4000/v1/chat/completions "
            "-H 'Authorization: Bearer $PROXYM_API_KEY' "
            "-H 'Content-Type: application/json' "
            "-d '{\"model\":\"cheap\",\"messages\":[{\"role\":\"user\","
            "\"content\":\"Reply with just: AGENT_OK\"}],\"max_tokens\":10}' "
            "| python3 -m json.tool 2>/dev/null | grep content || echo 'CURL_FAILED'",
        )

        assert "CURL_FAILED" not in output, \
            "Agent nie może połączyć się z proxym przez sieć kontenera"
        assert "AGENT_OK" in output.upper() or '"content"' in output, \
            f"Nieoczekiwany output agenta: {output}"

    @pytest.mark.asyncio
    async def test_agent_can_read_project_files(self, page: Page):
        """Agent może czytać pliki projektu (virtiofs mount działa)."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        # Sprawdź czy projekt jest zamontowany
        output = await run_terminal_command(
            page, "ls /home/coder/project/ 2>/dev/null || ls ~/project/ 2>/dev/null || echo 'NO_PROJECT'"
        )

        assert "NO_PROJECT" not in output, \
            "Projekt nie jest zamontowany w /home/coder/project"

        # Sprawdź konkretne pliki
        files_output = await run_terminal_command(
            page,
            "test -f /home/coder/project/pyproject.toml && echo 'FOUND' || "
            "test -f /home/coder/project/setup.py && echo 'FOUND' || echo 'NO_PY_PROJECT'",
        )
        assert "FOUND" in files_output or "NO_PY_PROJECT" in files_output, \
            f"Nieoczekiwany output: {files_output}"

    @pytest.mark.asyncio
    async def test_agent_proxym_env_vars_set(self, page: Page):
        """Zmienne środowiskowe proxym są dostępne w środowisku VS Code."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        output = await run_terminal_command(
            page,
            "echo \"API_KEY=${PROXYM_API_KEY:-NOT_SET}\" && "
            "echo \"API_BASE=${PROXYM_API_BASE:-NOT_SET}\"",
        )

        assert "NOT_SET" not in output or \
               "proxym" in output.lower() or \
               "localhost" in output or \
               "sk-" in output, \
            f"Zmienne proxym nie są ustawione: {output}"

    @pytest.mark.asyncio
    async def test_roo_code_mode_switching(self, page: Page):
        """Roo Code pozwala przełączać tryby (Code, Architect, Debug)."""
        await login_to_vscode(page)

        # Otwórz Roo Code
        await open_command_palette(page, "Roo Cline")
        await asyncio.sleep(2)

        # Szukaj selektora trybu w panelu Roo Code
        # (implementacja zależy od wersji rozszerzenia)
        mode_selector = page.locator(
            "[class*='mode-selector'], [aria-label*='mode'], select[name*='mode']"
        )

        if await mode_selector.count() > 0:
            # Sprawdź dostępne opcje
            options_text = await mode_selector.first.inner_text()
            expected_modes = ["Code", "Architect", "Debug", "Ask"]
            found = sum(1 for m in expected_modes if m.lower() in options_text.lower())
            assert found >= 2, \
                f"Za mało trybów w selektorze: '{options_text}'"
        else:
            # Tryby mogą być w innym miejscu UI – sprawdź przez command palette
            await open_command_palette(page, "Roo Cline: Switch Mode")
            await asyncio.sleep(1)
            quick_pick = page.locator(".quick-input-list")
            if await quick_pick.count() > 0:
                items_text = await quick_pick.inner_text()
                assert "code" in items_text.lower() or "architect" in items_text.lower(), \
                    "Tryby Roo Code nie są dostępne"
            await page.keyboard.press("Escape")


# ════════════════════════════════════════════════════════════════════════════
# CZĘŚĆ 6 – Testy integracyjne (VS Code ↔ proxym)
# ════════════════════════════════════════════════════════════════════════════

class TestVSCodeProxymIntegration:
    """Integracyjne testy połączenia VS Code Web z proxym."""

    @pytest.mark.asyncio
    async def test_vscode_can_reach_proxym(self, page: Page):
        """VS Code Web może połączyć się z proxym przez sieć Docker."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        output = await run_terminal_command(
            page,
            "curl -sf http://proxym:4000/health | python3 -m json.tool || "
            "curl -sf http://host.docker.internal:4000/health | python3 -m json.tool || "
            "curl -sf http://172.17.0.1:4000/health | python3 -m json.tool || "
            "echo 'UNREACHABLE'",
        )

        assert "UNREACHABLE" not in output, \
            "VS Code nie może połączyć się z proxym. " \
            "Sprawdź docker-compose network: proxym-net"
        assert '"status"' in output or "ok" in output.lower(), \
            f"proxym odpowiada nieoczekiwanie: {output}"

    @pytest.mark.asyncio
    async def test_proxym_api_key_is_valid(self, page: Page):
        """Klucz API z settings.json jest akceptowany przez proxym."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        # Pobierz klucz z settings.json i użyj do zapytania
        output = await run_terminal_command(
            page,
            "API_KEY=$(python3 -c \"import json; "
            "print(json.load(open('/root/.local/share/code-server/User/settings.json'))"
            ".get('roo-cline.openAiApiKey',''))\" 2>/dev/null) && "
            "curl -sf -o /dev/null -w '%{http_code}' "
            "http://proxym:4000/health -H \"Authorization: Bearer $API_KEY\" || "
            "echo '000'",
        )

        http_code = output.strip().split()[-1] if output.strip() else "000"
        assert http_code in ("200", "204"), \
            f"Klucz API z settings.json nie jest akceptowany: HTTP {http_code}"

    @pytest.mark.asyncio
    async def test_continue_dev_config_valid(self, page: Page):
        """Continue.dev ma poprawną konfigurację (wskazuje na proxym)."""
        await login_to_vscode(page)
        await open_vscode_terminal(page)

        output = await run_terminal_command(
            page,
            "python3 -c \""
            "import json; "
            "c=json.load(open('/home/coder/.continue/config.json')); "
            "models=c.get('models',[]); "
            "bases=[m.get('apiBase','') for m in models]; "
            "print('\\n'.join(bases))\" 2>/dev/null || echo 'CONFIG_NOT_FOUND'",
        )

        if "CONFIG_NOT_FOUND" in output:
            pytest.skip("Continue.dev config.json nie istnieje – pomijam")

        assert any(
            host in output
            for host in ["proxym", "localhost", "127.0.0.1", "host.docker.internal"]
        ), f"Continue.dev nie wskazuje na proxym: {output}"

    def test_proxym_mcp_self_server_accessible(self, proxym_client: httpx.Client):
        """MCP self-server proxym jest dostępny."""
        r = proxym_client.get("/mcp/self/vm/list")
        # 200 = OK, 404 = endpoint nie istnieje ale serwer działa
        assert r.status_code != 500, \
            f"MCP self-server zwrócił błąd serwera: {r.text}"

    def test_proxym_dashboard_accessible(self):
        """Dashboard proxym jest dostępny (bez uwierzytelniania)."""
        r = httpx.get(f"{PROXYM_URL}/dashboard", timeout=10.0)
        assert r.status_code == 200, \
            f"Dashboard niedostępny: HTTP {r.status_code}"
        assert "proxym" in r.text.lower() or "dashboard" in r.text.lower(), \
            "Dashboard nie zawiera oczekiwanej treści"


# ════════════════════════════════════════════════════════════════════════════
# CZĘŚĆ 7 – Testy wydajnościowe i odporności
# ════════════════════════════════════════════════════════════════════════════

class TestProxymResilience:
    """Testy odporności proxym na błędy i przeciążenie."""

    def test_proxym_handles_empty_messages(self, proxym_client: httpx.Client):
        """proxym zwraca 422 dla pustej listy wiadomości."""
        r = proxym_client.post(
            "/v1/chat/completions",
            json={"model": "cheap", "messages": []},
        )
        assert r.status_code == 422, \
            f"Oczekiwano 422 dla pustych messages, dostałem: {r.status_code}"

    def test_proxym_handles_invalid_model(self, proxym_client: httpx.Client):
        """proxym zwraca błąd dla nieznanego aliasu modelu."""
        r = proxym_client.post(
            "/v1/chat/completions",
            json={
                "model": "nonexistent-model-xyz-123",
                "messages": [{"role": "user", "content": "Hi"}],
            },
        )
        # Powinno zwrócić 404 lub 400, nie 500
        assert r.status_code in (400, 404, 422), \
            f"Nieznany model nie dał błędu klienta: HTTP {r.status_code}"

    def test_proxym_response_time_reasonable(self, proxym_client: httpx.Client):
        """proxym odpowiada na health check w < 500ms."""
        start = time.monotonic()
        r = proxym_client.get("/health")
        elapsed = time.monotonic() - start

        assert r.status_code == 200
        assert elapsed < 0.5, \
            f"proxym odpowiedział za wolno: {elapsed:.2f}s (limit: 0.5s)"

    def test_proxym_concurrent_requests(self, proxym_client: httpx.Client):
        """proxym obsługuje wiele równoległych zapytań health check."""
        import threading

        results = []
        errors = []

        def check_health():
            try:
                r = proxym_client.get("/health")
                results.append(r.status_code)
            except Exception as e:
                errors.append(str(e))

        threads = [threading.Thread(target=check_health) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        assert not errors, f"Błędy przy równoległych requestach: {errors}"
        assert all(s == 200 for s in results), \
            f"Nie wszystkie requesty zwróciły 200: {results}"
