# System Architecture Analysis

## Overview

- **Project**: proxy
- **Language**: python
- **Files**: 78
- **Lines**: 24959
- **Functions**: 809
- **Classes**: 77
- **Avg CC**: 3.8
- **Critical (CC≥10)**: 49

## Architecture

### TODO/ (2 files, 840L, 53 functions)

- `voice_fixed.jsx` — 613L, 42 methods, CC↑68
- `vscode_api.py` — 227L, 11 methods, CC↑5

### docs/open-webui-tools/ (1 files, 90L, 9 functions)

- `proxym_tools.py` — 90L, 9 methods, CC↑1

### frontend/ (1 files, 6L, 0 functions)

- `proxym-dashboard.jsx` — 6L, 0 methods, CC↑0

### htmlcov/ (1 files, 735L, 65 functions)

- `coverage_html_cb_dd2e7eb5.js` — 735L, 65 methods, CC↑21

### root/ (1 files, 14L, 0 functions)

- `project.sh` — 14L, 0 methods, CC↑0

### scripts/ (4 files, 273L, 3 functions)

- `proxym-voice-chat.py` — 73L, 3 methods, CC↑5
- `jetson-entrypoint.sh` — 43L, 0 methods, CC↑0
- `proxym-voice-server.sh` — 64L, 0 methods, CC↑0
- `setup.sh` — 93L, 0 methods, CC↑0

### services/vscode/ (1 files, 333L, 1 functions)

- `entrypoint.sh` — 333L, 1 methods, CC↑0

### src/proxym/ (4 files, 634L, 39 functions)

- `ctl.py` — 362L, 34 methods, CC↑4
- `config.py` — 123L, 3 methods, CC↑3
- `main.py` — 146L, 2 methods, CC↑3
- `__init__.py` — 3L, 0 methods, CC↑0

### src/proxym/accounts/ (1 files, 346L, 20 functions)

- `__init__.py` — 346L, 20 methods, CC↑10

### src/proxym/api/ (11 files, 2267L, 108 functions)

- `completions.py` — 193L, 7 methods, CC↑23
- `diagnostics.py` — 628L, 18 methods, CC↑14
- `console.py` — 177L, 4 methods, CC↑10
- `_pipeline.py` — 299L, 16 methods, CC↑7
- `context_api.py` — 153L, 7 methods, CC↑7
- _6 more files_

### src/proxym/cache/ (1 files, 333L, 10 functions)

- `__init__.py` — 333L, 10 methods, CC↑9

### src/proxym/cli/ (12 files, 1505L, 73 functions)

- `tickets.py` — 311L, 13 methods, CC↑12
- `_client.py` — 39L, 3 methods, CC↑9
- `chat.py` — 215L, 12 methods, CC↑9
- `accounts.py` — 75L, 3 methods, CC↑7
- `browser.py` — 65L, 4 methods, CC↑6
- _7 more files_

### src/proxym/context/ (5 files, 613L, 24 functions)

- `detector.py` — 208L, 9 methods, CC↑9
- `session.py` — 247L, 12 methods, CC↑7
- `tool_selector.py` — 101L, 2 methods, CC↑5
- `_context.py` — 33L, 1 methods, CC↑3
- `__init__.py` — 24L, 0 methods, CC↑0

### src/proxym/dashboard/ (4 files, 1055L, 75 functions)

- `tickets.py` — 329L, 20 methods, CC↑17
- `__init__.py` — 660L, 39 methods, CC↑13
- `panel.jsx` — 36L, 6 methods, CC↑10
- `api.js` — 30L, 10 methods, CC↑3

### src/proxym/dashboard/components/ (10 files, 1867L, 132 functions)

- `voice.jsx` — 521L, 46 methods, CC↑70
- `logs.jsx` — 158L, 9 methods, CC↑34
- `vms.jsx` — 275L, 30 methods, CC↑32
- `tickets.jsx` — 471L, 20 methods, CC↑20
- `diagnostics.jsx` — 117L, 4 methods, CC↑16
- _5 more files_

### src/proxym/dashboard/components/diagnostics/ (5 files, 211L, 16 functions)

- `DiagConfig.jsx` — 59L, 4 methods, CC↑29
- `DiagExtensions.jsx` — 51L, 3 methods, CC↑20
- `DiagAgent.jsx` — 51L, 3 methods, CC↑11
- `DiagInfrastructure.jsx` — 28L, 2 methods, CC↑10
- `helpers.jsx` — 22L, 4 methods, CC↑4

### src/proxym/dashboard/hooks/ (1 files, 148L, 25 functions)

- `useDashboardData.js` — 148L, 25 methods, CC↑8

### src/proxym/dashboard/utils/ (1 files, 34L, 12 functions)

- `formatters.js` — 34L, 12 methods, CC↑7

### src/proxym/mcp/ (5 files, 729L, 30 functions)

- `client.py` — 148L, 4 methods, CC↑6
- `router.py` — 95L, 4 methods, CC↑5
- `registry.py` — 113L, 8 methods, CC↑4
- `self_server.py` — 349L, 14 methods, CC↑4
- `__init__.py` — 24L, 0 methods, CC↑0

### src/proxym/middleware/ (1 files, 70L, 4 functions)

- `__init__.py` — 70L, 4 methods, CC↑6

### src/proxym/providers/ (1 files, 331L, 4 functions)

- `__init__.py` — 331L, 4 methods, CC↑8

### src/proxym/router/ (2 files, 618L, 28 functions)

- `__init__.py` — 355L, 14 methods, CC↑9
- `strategy.py` — 263L, 14 methods, CC↑9

### src/proxym/virt/ (13 files, 1598L, 69 functions)

- `_config.py` — 94L, 1 methods, CC↑9
- `_vm_config.py` — 220L, 7 methods, CC↑9
- `browser_profiles.py` — 325L, 11 methods, CC↑9
- `_lifecycle.py` — 233L, 12 methods, CC↑7
- `_state.py` — 94L, 5 methods, CC↑7
- _8 more files_

### src/proxym/virt/profiles/ (1 files, 69L, 4 functions)

- `__init__.py` — 69L, 4 methods, CC↑5

### src/proxym/watch/ (2 files, 150L, 5 functions)

- `__init__.py` — 146L, 5 methods, CC↑5
- `client.py` — 4L, 0 methods, CC↑0

## Key Exports

- **VoiceChat** (function, CC=70) ⚠ split
- **processInput** (function, CC=20) ⚠ split
- **formatToolResult** (function, CC=19) ⚠ split
- **VoiceChat** (function, CC=68) ⚠ split
- **processInput** (function, CC=21) ⚠ split
- **ctrl** (function, CC=15) ⚠ split
- **formatToolResult** (function, CC=19) ⚠ split
- **LogPanel** (function, CC=34) ⚠ split
- **VMsPanel** (function, CC=32) ⚠ split
- **DiagRooConfig** (function, CC=29) ⚠ split
- **chat_completions** (function, CC=23) ⚠ split
- **table** (function, CC=21) ⚠ split
- **table_body_rows** (function, CC=21) ⚠ split
- **no_rows** (function, CC=21) ⚠ split
- **footer** (function, CC=21) ⚠ split
- **ratio_columns** (function, CC=21) ⚠ split
- **filter_handler** (function, CC=21) ⚠ split
- **DiagExtensions** (function, CC=20) ⚠ split
- **TicketsPanel** (function, CC=20) ⚠ split
- **Sprint** (class, CC̄=7.0)
- **TicketManager** (class, CC̄=4.2)
  - `list_tickets` CC=17 ⚠ split
- **DiagnosticsPanel** (function, CC=16) ⚠ split
- **AccountCredentials** (class, CC̄=5.0)
- **ProjectsConfig** (class, CC̄=9.0)
- **_StateMixin** (class, CC̄=5.0)
- **_SnapshotMixin** (class, CC̄=5.0)

## Hotspots (High Fan-Out)

- **VoiceChat** — fan-out=54: Orchestrates 54 calls
- **VoiceChat** — fan-out=52: Orchestrates 52 calls
- **chat_completions** — fan-out=33: OpenAI-compatible chat completions with intelligent routing.

Extra headers:
  X
- **useDashboardData** — fan-out=20: Orchestrates 20 calls
- **run_all_tests** — fan-out=19: Run all diagnostic tests and return comprehensive status.
- **LogPanel** — fan-out=19: Orchestrates 19 calls
- **TicketsPanel** — fan-out=18: Orchestrates 18 calls

## Refactoring Priorities

| # | Action | Impact | Effort |
|---|--------|--------|--------|
| 1 | Split VoiceChat (CC=68 → target CC<10) | high | low |
| 2 | Split LogPanel (CC=34 → target CC<10) | high | low |
| 3 | Split VoiceChat (CC=70 → target CC<10) | high | low |
| 4 | Split VMsPanel (CC=32 → target CC<10) | high | low |
| 5 | Split DiagRooConfig (CC=29 → target CC<10) | high | low |
| 6 | Split god module src/proxym/dashboard/components/voice.jsx (521L, 0 classes) | high | high |
| 7 | Split god module TODO/voice_fixed.jsx (613L, 0 classes) | high | high |
| 8 | Split god module htmlcov/coverage_html_cb_dd2e7eb5.js (735L, 0 classes) | high | high |
| 9 | Split god module src/proxym/api/diagnostics.py (628L, 0 classes) | high | high |
| 10 | Split god module src/proxym/dashboard/__init__.py (660L, 10 classes) | high | high |

## Context for LLM

When suggesting changes:
1. Start from hotspots and high-CC functions
2. Follow refactoring priorities above
3. Maintain public API surface — keep backward compatibility
4. Prefer minimal, incremental changes

