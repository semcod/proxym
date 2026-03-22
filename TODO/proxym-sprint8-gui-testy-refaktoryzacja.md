---
title: "proxym sprint 8 — GUI testy VS Code, refaktoryzacja panel.jsx, co dalej"
date: 2026-03-22
status: draft
tags: [proxym, testy, playwright, vscode, panel-jsx, refaktoryzacja]
project: proxym
---

# proxym sprint 8 — testy GUI VS Code i dalsze kroki refaktoryzacji

## Stan projektu (2026-03-22)

| Metryka | Wartość | Cel |
|---------|---------|-----|
| Moduły | 91 | stabilne |
| Funkcje | 525 | stabilne |
| CC̄ | **3.3** | ≤ 2.3 |
| max-CC (prawdziwy*) | **34** (VMsPanel) | ≤ 10 |
| god-modules Python | **0** ✅ | 0 |
| cycles | **0** ✅ | 0 |
| RISKS | **0** ✅ | 0 |
| Testy | 27 plików | 30 |

*Po dodaniu `.toonignore` dla `htmlcov/` CC=21 znikają z HEALTH.

---

## Nowe testy GUI — co i jak testować

### Architektura testów

```
tests/vscode/
  test_vscode_gui.py   ← 7 klas, 35+ testów
  conftest.py          ← setup Docker services
  pytest.ini           ← konfiguracja

Części testów:
  1. TestVSCodeLogin            — logowanie, workspace, explorer
  2. TestVSCodeExtensions       — Roo Code, Python, Ruff zainstalowane
  3. TestRooCodeConfiguration   — settings.json, aliasy modeli, Opus mode
  4. TestProxyLLM               — bezpośrednie zapytania do proxym API
  5. TestRooCodeAgent           — panel Roo Code, terminal, virtiofs
  6. TestVSCodeProxymIntegration — sieć Docker, klucze API, Continue.dev
  7. TestProxymResilience       — odporność na błędy, czas odpowiedzi
```

### Uruchomienie

```bash
# Zainstaluj zależności testowe
pip install playwright pytest-playwright pytest-asyncio httpx
playwright install chromium

# Test 1: Tylko proxym API (bez GUI, szybkie)
PROXYM_URL=http://localhost:4000 PROXYM_KEY=sk-proxym-changeme \
pytest tests/vscode/test_vscode_gui.py::TestProxyLLM -v

# Test 2: Pełne GUI (wymaga działającego VS Code Web)
VSCODE_URL=http://localhost:8080 VSCODE_PASSWORD=proxym-dev \
PROXYM_URL=http://localhost:4000 PROXYM_KEY=sk-proxym-changeme \
pytest tests/vscode/test_vscode_gui.py -v

# Test 3: Z automatycznym uruchomieniem usług Docker
START_SERVICES=true \
pytest tests/vscode/test_vscode_gui.py -v --headed

# Test 4: Tylko testy odporności (bez GUI, bez agenta)
pytest tests/vscode/test_vscode_gui.py::TestProxymResilience \
       tests/vscode/test_vscode_gui.py::TestProxyLLM -v

# CI/CD pipeline (szybkie, bez headed browser)
pytest tests/vscode/ -v -k "not agent" --timeout=60
```

---

## Co testuje każda klasa

### `TestVSCodeLogin` — czy można się zalogować

```python
test_vscode_reachable            # HTTP 200 na głównej stronie
test_login_with_password         # hasło otwiera edytor
test_wrong_password_rejected     # błędne hasło → brak dostępu
test_workspace_loads_project     # tytuł zawiera nazwę projektu
test_explorer_panel_shows_files  # pliki projektu widoczne
```

### `TestVSCodeExtensions` — czy rozszerzenia są zainstalowane

```python
test_extensions_panel_accessible          # Ctrl+Shift+X działa
test_roo_code_extension_installed         # Roo Code w panelu rozszerzeń
test_roo_code_icon_in_sidebar             # ikona w activity bar
test_python_extension_installed           # ms-python.python
test_all_required_extensions_via_terminal # code-server --list-extensions
```

### `TestRooCodeConfiguration` — poprawna konfiguracja LLM

```python
test_settings_json_has_proxym_url    # openAiBaseUrl → proxym
test_settings_json_has_api_key       # klucz API ustawiony
test_mode_configs_have_model_aliases # cheap/balanced/premium/free/local
test_custom_opus_mode_exists         # tryb Opus w customModes
test_roo_code_panel_opens            # panel otwiera się bez błędów
```

### `TestProxyLLM` — proxym API działa

```python
test_proxym_health                  # /health → {"status": "ok"}
test_proxym_lists_models            # /v1/models → aliasy cheap/balanced/...
test_proxym_cheap_completion        # "cheap" → Haiku odpowiada
test_proxym_balanced_completion     # "balanced" → Sonnet odpowiada
test_proxym_cost_header_present     # X-Proxym-Cost w response headers
test_proxym_streaming               # SSE chunks poprawne
test_proxym_budget_endpoint         # /v1/budget → dane budżetowe
test_proxym_explicit_tier_routing   # X-Task-Tier: complex → droższy model
test_proxym_auth_required           # zły klucz → 401/403
test_proxym_context_delta_push      # /v1/context/delta → 200/201
```

### `TestRooCodeAgent` — agent wykonuje zadania

```python
test_roo_code_panel_renders           # panel bez błędów JS
test_agent_simple_task_via_terminal   # curl z VS Code → proxym → odpowiedź
test_agent_can_read_project_files     # /home/coder/project zamontowany
test_agent_proxym_env_vars_set        # $PROXYM_API_KEY w środowisku
test_roo_code_mode_switching          # przełączanie Code/Architect/Debug
```

---

## Dalsze kroki refaktoryzacji

### P0 — `.toonignore` (5 minut)

```bash
cat >> .toonignore << 'EOF'
htmlcov/
services/vscode/
project/examples/
*.min.js
EOF
```

Po tym HEALTH traci 6 fałszywych alarmów (tabele htmlcov).

---

### P1 — `panel.jsx` 744L → split na pliki

`panel.jsx` to jedyny pozostały god-module. Wszystkie 10 ostrzeżeń CC w `evolution.toon` (oprócz VMsPanel/LogPanel) pochodzi z `htmlcov/` — po `.toonignore` zostaną tylko:

- VMsPanel CC=34 (sortedVms CC=19, comparison CC=17 — logika sortowania VM)
- LogPanel CC=29 (filteredLogs, errorCount, warnCount)
- AccountRow CC=11

**Kolejność split (bezpieczna, krok po kroku):**

```
Krok 1 — formatters.js (pure functions, zero deps, 0 risk):
  src/proxym/dashboard/utils/formatters.js
  export { formatDate, formatDuration, formatSize, StateBadge }

Krok 2 — useVMSort + useVMSelection hooks:
  src/proxym/dashboard/hooks/useVMSort.js
    → wydziela: sortedVms, comparison, aOrder, bOrder, aSize, bSize
  src/proxym/dashboard/hooks/useVMSelection.js
    → wydziela: handleSelect, handleSelectAll, handleBulkAction

  VMsPanel po: CC=34 → CC ≤ 6

Krok 3 — LogPanel hooks:
  src/proxym/dashboard/hooks/useLogFilter.js
    → wydziela: filteredLogs, errorCount, warnCount, level
  src/proxym/dashboard/components/LogRow.jsx
    → pojedynczy wiersz logu

  LogPanel po: CC=29 → CC ≤ 5

Krok 4 — komponenty UI (prezentacyjne, bez stanu):
  src/proxym/dashboard/components/StatusBadge.jsx
  src/proxym/dashboard/components/CostBar.jsx
  src/proxym/dashboard/components/Card.jsx

Krok 5 — ModelsTable, AccountRow, AccountsPanel:
  src/proxym/dashboard/components/ModelsTable.jsx
  src/proxym/dashboard/components/AccountRow.jsx     CC=11 → CC ≤ 4
  src/proxym/dashboard/components/NewAccountForm.jsx
  src/proxym/dashboard/components/AccountsPanel.jsx

Krok 6 — layout:
  src/proxym/dashboard/components/DashboardHeader.jsx
  src/proxym/dashboard/components/TabNav.jsx
  src/proxym/dashboard/components/CostSummary.jsx
  src/proxym/dashboard/components/OverviewTab.jsx

panel.jsx po: ~744L → ~50L (tylko Dashboard + root)
```

**Ograniczenie techniczne:** `panel.jsx` jest serwowany inline (bez build step). Nowe pliki są dołączane jako `<script>` tagi przez `frontend.py`. Endpoint `dashboard_jsx` musi serwować listę plików zamiast jednego.

```python
# src/proxym/api/frontend.py — zmiana
@router.get("/dashboard.jsx")
async def dashboard_jsx():
    """Serwuj panel.jsx (i opcjonalnie import mapy komponentów)."""
    # TODO: po splicie serwuj bundle lub wiele script tagów
    return _serve_file([...], media_type="text/javascript")
```

---

### P2 — `_create_vm_clonebox` CC=11 (1h)

```python
# src/proxym/virt/_lifecycle.py

# PRZED: _create_vm_clonebox CC=11, fan=16 — wszystko razem
def _create_vm_clonebox(self, config: VMConfig) -> None:
    # walidacja + konfiguracja cloud-init + wywołanie clonebox + finalizacja

# PO: 3 czyste funkcje + orkiestrator
def _validate_vm_prerequisites(self, config: VMConfig) -> None:
    """Sprawdź clonebox dostępny, profil istnieje. CC ≤ 3"""
    if not self._check_clonebox():
        raise RuntimeError("clonebox nie jest zainstalowany")
    if not self._get_clonebox().get_profile_path(config.tool):
        raise ValueError(f"Profil '{config.tool}' nie istnieje")

def _prepare_clonebox_config(self, config: VMConfig) -> dict:
    """Wygeneruj cloud-init config. CC ≤ 4"""
    return self._inject_vm_config(config)

def _finalize_vm_after_create(self, config: VMConfig) -> None:
    """Zapisz klucz VM, zarejestruj w konfiguracji. CC ≤ 3"""
    self._save_config(config)

def _create_vm_clonebox(self, config: VMConfig) -> None:
    """Orkiestrator: validate → prepare → run → finalize. CC ≤ 3"""
    self._validate_vm_prerequisites(config)
    cb_config = self._prepare_clonebox_config(config)
    result = self._get_clonebox().create_vm(config.name, ...)
    if not result.success:
        raise RuntimeError(f"clonebox create_vm failed: {result.stderr}")
    self._finalize_vm_after_create(config)
```

---

### P3 — Brakujące testy (3h)

```
tests/
  vscode/test_vscode_gui.py     ← NOWE (ten plik)
  test_lifecycle.py              ← _create_vm_clonebox (mock clonebox)
  test_vm_config.py              ← _render_template, _inject_vm_config
  test_vscode_cli.py             ← cmd_vscode_start/stop/open/logs
```

**`test_lifecycle.py`** — priorytet wysoki (krytyczna ścieżka):

```python
class TestLifecycleMixin:
    def test_create_vm_calls_clonebox(self, mock_clonebox):
        """create_vm wywołuje clonebox z poprawnymi argumentami."""

    def test_create_vm_validates_prerequisites(self):
        """create_vm rzuca RuntimeError gdy clonebox niedostępny."""

    def test_create_vm_injects_config(self, mock_clonebox, tmp_path):
        """create_vm wstrzykuje cloud-init config z env vars."""

    def test_start_vm_calls_clonebox_start(self, mock_clonebox):
        """start_vm wywołuje clonebox start z vm_id."""

    def test_stop_vm_force_flag(self, mock_clonebox):
        """stop_vm --force przekazuje flagę do clonebox."""
```

---

### P4 — Dashboard split (opcjonalny, niski priorytet)

`dashboard/__init__.py` 401L z 24 endpointami to za dużo. Wydzielić po domenach:

```
src/proxym/dashboard/
  __init__.py      ← rejestracja sub-routerów, ~30L
  _accounts.py     ← list/create/get/delete/bind_tool, ~100L
  _vms.py          ← list/create/start/stop/pause/snapshot/switch, ~120L
  _costs.py        ← cost_summary, cost_detailed, ~60L
  _system.py       ← system_status, list_providers, get_logs, ~80L
```

---

## Plan sprintu 8

```
Tydzień 1 — Testy VS Code + .toonignore:

  Dzień 1 (30min):
    ✓ .toonignore → htmlcov/, services/vscode/, project/examples/

  Dzień 2–3 (4h):
    ✓ tests/vscode/test_vscode_gui.py (zintegruj z projektem)
    ✓ tests/vscode/conftest.py
    ✓ Uruchom: pytest tests/vscode/::TestProxyLLM -v
    ✓ Uruchom: pytest tests/vscode/::TestVSCodeLogin -v --headed

  Dzień 4 (2h):
    ✓ test_lifecycle.py
    ✓ test_vm_config.py

  Dzień 5 (1h):
    ✓ test_vscode_cli.py

Tydzień 2 — Frontend split:

  Dzień 6 (1h):
    ✓ utils/formatters.js — pure formatters
    ✓ Zaktualizuj frontend.py żeby serwował nowy plik

  Dzień 7–8 (3h):
    ✓ hooks/useVMSort.js + hooks/useVMSelection.js
    ✓ VMsPanel refaktor CC=34 → CC ≤ 6

  Dzień 9 (2h):
    ✓ hooks/useLogFilter.js + LogRow.jsx
    ✓ LogPanel refaktor CC=29 → CC ≤ 5

  Dzień 10 (2h):
    ✓ _create_vm_clonebox CC=11 → 3 funkcje
    ✓ Uruchom code2llm — weryfikacja metryk celu
```

---

## Metryki celu po sprincie 8

```
                      Teraz    Cel po sprincie 8
CC̄                   3.3   →  ≤ 2.3
max-CC (prawdziwy)    34    →  ≤ 8   (VMsPanel → hooki)
god-modules           0     →  0
high-CC(≥10) prawdz.  4     →  0
cycles                0     →  0
testy                27     →  30+
pokrycie              ~65%  →  ≥ 75%
```
