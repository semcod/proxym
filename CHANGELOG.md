# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.87] — 2026-03-24

### Added
- **Ticket deduplication** — `proxym ticket dedup [--execute]` CLI command and `POST /dashboard/tickets/dedup` API endpoint
  - Finds duplicate tickets by normalised (task, project_id, type) tuple
  - Keeps the ticket with the most activity (comments, tool assignments, latest updates)
  - Dry-run mode by default; use `--execute` to apply changes
  - Integrated into both CLI shell and web API (dashboard)
- `TicketManager.find_duplicates()` method in the core ticket manager

### Fixed
- Cleaned up 78 duplicate tickets from the database using the new dedup tool

### Docs
- Updated `CLI_USAGE.md` with dedup command documentation
- Updated `API.md` with `POST /tickets/dedup` endpoint reference
- Updated TODO audit report with completed dedup task

## [Unreleased]

### Added
- **SQLite persistence for all managers** — tickets, sprints, milestones, accounts, environments, projects, and users all persist to a single SQLite file via `SQLiteNamespaceStore`
- **`PROXYM_DATA_DIR` environment variable** — override the default SQLite path (`~/.local/share/proxym/proxym.sqlite`) for Docker containers and custom deployments
- **Docker volume persistence** — `PROXYM_DATA_DIR=/app/data` in `docker-compose.yml` ensures data survives container recreation via the `proxym-data` volume
- **LLM fallback execution** — when tool binaries (aider, claude-code, etc.) are not available, adapters delegate to `_llm_fallback_execute()` via OpenRouter (`anthropic/claude-sonnet-4.6`); execution metadata (model, tokens, duration) stored in `ToolResult.execution_metadata`
- **Tool instance support** — `ToolInstance` metadata for host and docker-backed runtime instances; availability checks consider either host binary or docker-backed instance
- **Instance-aware environment assignments** — `/dashboard/environments/assign` accepts `instance_name`, snapshots expose `tool_instance_name` on payloads
- **CostLedger Redis persistence** — daily/monthly spend counters survive restarts via Redis keys (`proxym:cost:day:YYYY-MM-DD`, `proxym:cost:month:YYYY-MM`) with automatic TTL expiry; graceful fallback to in-memory when Redis is unavailable
- **Dashboard tabs** — 14 tabs: Home, Overview, Projects, Tasks, Voice, Accounts, Models, VMs, Tools, Environments, Users, Setup, Diagnostics, System
- **Pure-Python git fallback** — `sync-from-git` reads loose and packed objects from `.git` when `git` binary is unavailable (useful in `proxy-dev` container)
- **Comprehensive SQLite persistence tests** — `test_sqlite_persistence.py` with 21 tests covering all managers, env var override, and cross-manager shared SQLite file integrity
- **Voice Chat Interface** (`proxym chat [--voice] [--tts]`)
  - DSL parser for natural language commands in Polish and English (zero-token, no LLM)
  - LLM fallback with MCP tool calling for complex queries
  - Voice input via Faster-Whisper local STT (`pip install proxym[voice]`)
  - Text-to-speech output via espeak-ng / Piper (`pip install proxym[tts]`)
- **MCP Self-Server** at `/mcp/self/tools/*` — exposes VM, account, model, and log management as HTTP tools for LLM function calling
- **Open WebUI integration** — drop-in tools file at `docs/open-webui-tools/proxym_tools.py`
- **DSL YAML config** — user-customizable command patterns at `~/.config/proxym/dsl.yaml`
- New optional dependency groups: `voice`, `tts`
- Tests: `test_dsl.py` (35 tests), `test_self_mcp.py` (8 tests), `test_chat.py` (8 tests)

### Fixed
- **Docker SQLite persistence** — containers now write to the mounted volume (`/app/data/proxym.sqlite`) instead of ephemeral container filesystem
- **Dashboard tab sync** — `setTab` now calls `updateUrlParams` to sync `action` and `context` query params to the URL, preventing stale state after tab switch
- **Dashboard URL canonicalization** — `tasks` remains the canonical task route and URL state is normalized on page load to keep tab, action, and context in sync
- **API completions**: Fixed `MagicMock` serialization in `_response_to_dict` — check `isinstance(dict)` before accepting `model_dump()` result; guard `_usage_tokens` against non-int values
- **API completions**: Model alias resolution now searches MODELS by `litellm_model` string, not just registry key — fixes `cheap`/`premium` routing to correct models
- **API completions**: Generic upstream exceptions return 502 consistently; `httpx` retry-path inner failures return 503
- **Context API**: Removed duplicate `/v1/context/stats` route from `system.py` that shadowed `context_api.py` (broke test patching); fixed compat-key spread order so `projects_tracked`/`tokens_total` are present
- **Context API**: Accept legacy delta payload format (`payload` + `version`) alongside `project_id` + `diff_text`
- **Auth middleware**: `_accepted_tokens()` dynamically reads `get_settings()` so env-patched test keys are recognized after settings cache clear
- **Dashboard exports**: Re-export `cost_summary`, `get_logs`, `list_accounts`, `list_vms`, `start_vm`, `stop_vm`, `snapshot_vm` from `proxym.dashboard` package for `voice_actions.py`
- **Console endpoint**: Fixed `_vms` import collision — import function from `_vms` sub-module directly instead of package-level module name
- **Test fixtures**: `authed_client` no longer mutates the shared `client` fixture (separate `TestClient` instance); dashboard/tickets test fixtures now reset singletons on correct sub-modules (`_accounts`, `_costs`, `_system`, `_vms`, `_tickets_api`); e2e/project-e2e fixtures patch env vars and reset `_state` singletons
- **CLI accounts**: Guard `status_code >= 400` check with `isinstance(int)` to handle `MagicMock` responses
- Dashboard VM start endpoint no longer tries raw `virsh` subprocess fallback on failure
- MCP self-server auth bypass (`/mcp/` paths skip bearer token check like `/dashboard/`)

- add UnifiedImporter for planfile importers (fa0d52c)
- add Strategy execution integration (8dab6d7)
- add CI, FileAnalyzer and LLX integrations (7260ab6)
- add GitLab and Jira integrations via planfile (09a44f2)
- add GitHub integration via planfile with sync support (8d7edbf)
- add proxym.lib API for direct Python usage without HTTP server (b4f6113)
- configuration management system (280b680)
- configuration management system (c7d00e8)
- configuration management system (c6d1996)
- configuration management system (81f10dd)
- CLI interface improvements (918717b)
- CLI interface improvements (e4b72f4)
### Changed
- code analysis engine (e098a52)
- code analysis engine (eea6b9c)
- code analysis engine (493bf69)
- code analysis engine (07307ed)
- configuration management system (a7daff8)
- configuration management system (121b606)
- configuration management system (8597b7a)
- configuration management system (77735ef)
- code analysis engine (30eb280)
- code analysis engine (028458f)
- configuration management system (3063def)
- code analysis engine (5f8b086)
- code analysis engine (99411b8)
- CLI interface improvements (6594df2)
- intelligent code analysis pipeline (2bef5ab)
- code analysis engine (132698e)
- code analysis engine (0dec958)
- code analysis engine (f584720)
- code analysis engine (6294b79)
- code analysis engine (8b4d130)
- code analysis engine (afe949f)
- code analysis engine (27e9ebd)
- code analysis engine (06b7424)
- code analysis engine (0d5f6a5)
- code analysis engine (ebfe568)
- code analysis engine (02a58dd)
- code analysis engine (74fbd0e)
- code analysis engine (a31be07)
- CLI interface improvements (650bc56)
- code analysis engine (9914caf)
- code analysis engine (3ffc71e)
### Other
- refactoring (8a04797)
- refactoring (85ab102)
- draft (89f2d37)
- draft (7772588)
- draft (9e0216e)
- draft (8693e94)
- draft (94ee8df)

## [0.1.125] - 2026-06-29

### Docs
- Update README.md

### Test
- Update tests/test_domain_cqrs.py
- Update tests/test_nlp_e2e.py
- Update tests/test_tool_health.py

### Other
- Update VERSION
- Update uv.lock

## [0.1.123] - 2026-03-26

## [0.1.122] - 2026-03-26

## [0.1.121] - 2026-03-26

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/flow.png
- Update project/index.html
- ... and 5 more files

## [0.1.120] - 2026-03-26

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/flow.mmd
- Update project/flow.png
- Update project/index.html
- Update project/map.toon.yaml
- Update project/project.toon.yaml
- ... and 2 more files

## [0.1.119] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_domain_cqrs.py
- Update tests/test_nlp_e2e.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- ... and 2 more files

## [0.1.118] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_nlp_e2e.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- ... and 1 more files

## [0.1.117] - 2026-03-25

### Test
- Update tests/test_domain_cqrs.py
- Update tests/test_nlp_e2e.py

## [0.1.116] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/context.md

### Other
- Update project/calls.mmd
- Update project/calls.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/toon.toon.yaml

## [0.1.115] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/context.md

### Other
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- Update project/toon.toon.yaml
- ... and 1 more files

## [0.1.114] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/context.md

### Other
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.yaml
- Update project/toon.yaml
- Update project/validation.toon.yaml

## [0.1.113] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.yaml
- Update project/evolution.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.yaml
- Update project/toon.yaml

## [0.1.112] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/context.md

### Other
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/duplication.toon.yaml
- Update project/flow.mmd
- Update project/index.html

## [0.1.111] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_nlp_e2e.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.toon
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml

## [0.1.110] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_dashboard_integration.py
- Update tests/test_domain_cqrs.py
- Update tests/test_nlp_e2e.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon.toon
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml

## [0.1.109] - 2026-03-25

### Test
- Update tests/test_dashboard_integration.py
- Update tests/test_nlp_e2e.py

## [0.1.108] - 2026-03-25

### Docs
- Update docs/README.md
- Update examples/multi-project-nlp/nlp_comprehensive_report.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_dashboard_integration.py
- Update tests/test_domain_cqrs.py
- Update tests/test_tickets_api.py

### Other
- Update project/analysis.toon.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon
- Update project/evolution.toon.yaml
- Update project/flow.mmd
- Update project/index.html
- Update project/map.toon.yaml
- ... and 1 more files

## [0.1.107] - 2026-03-25

### Docs
- Update examples/multi-project-nlp/NLP_TEST_REPORT.md
- Update examples/multi-project-nlp/nlp_comprehensive_report.md

### Test
- Update tests/test_dashboard_integration.py
- Update tests/test_domain_cqrs.py
- Update tests/test_nlp_e2e.py
- Update tests/test_project_e2e.py

### Other
- Update examples/multi-project-nlp/benchmark.py
- Update examples/multi-project-nlp/quick_test.sh
- Update examples/multi-project-nlp/test_nlp_commands.sh
- Update examples/multi-project-nlp/test_nlp_comprehensive.sh
- Update examples/orchestrator-test/test_cli.sh

## [0.1.106] - 2026-03-25

### Docs
- Update docs/README.md
- Update examples/multi-project-nlp/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_tickets_api.py

### Other
- Update examples/multi-project-nlp/run.sh
- Update examples/orchestrator-test/test_complete.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 3 more files

## [0.1.105] - 2026-03-25

### Docs
- Update docs/README.md
- Update examples/chat-nlp-test/README.md
- Update project/README.md
- Update ~/github/README.md

### Test
- Update tests/conftest.py
- Update tests/e2e/test_new_features.py
- Update tests/test_dashboard_live.py
- Update tests/test_executor.py

### Other
- Update .env.example
- Update examples/chat-nlp-test/run.sh
- Update examples/dry-run-all-examples.sh
- Update examples/dry-run-commands.sh
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 10 more files

## [0.1.104] - 2026-03-25

### Docs
- Update docs/CLI_USAGE.md
- Update docs/README.md
- Update examples/TESTING_REPORT.md
- Update examples/multi-project/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update examples/multi-project/src/.gitignore
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 12 more files

## [0.1.103] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md

### Other
- Update examples/multi-project/run.sh
- Update examples/todo-app-ts/templates/store.ts
- Update project/analysis.json
- Update project/analysis.yaml
- Update project/duplication.toon
- Update project/index.html
- Update project/project.toon
- Update project/prompt.txt
- Update project/validation.toon
- Update src/proxym/dashboard/components/tools.jsx
- ... and 1 more files

## [0.1.102] - 2026-03-25

### Docs
- Update docs/README.md
- Update examples/TESTING_REPORT.md
- Update project/README.md
- Update project/context.md

### Other
- Update frontend/dashboard.html
- Update project/analysis.json
- Update project/analysis.toon
- Update project/analysis.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- ... and 16 more files

## [0.1.101] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_tools_registry.py

### Other
- Update .gitignore
- Update examples/todo-app-ts/run.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 8 more files

## [0.1.100] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 10 more files

## [0.1.99] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update examples/simple-3-tickets/run.sh
- Update examples/todo-app-ts/run.sh
- Update examples/todo-app-ts/templates/commands.ts
- Update examples/todo-app-ts/templates/format.ts
- Update examples/todo-app-ts/templates/index.ts
- Update examples/todo-app-ts/templates/store.ts
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- ... and 12 more files

## [0.1.98] - 2026-03-25

### Docs
- Update README.md
- Update docs/API.md
- Update docs/README.md
- Update project/context.md

### Test
- Update tests/test_executor.py
- Update tests/test_project_e2e.py
- Update tests/test_tickets.py
- Update tests/test_tickets_api.py
- Update tests/test_tools_api.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- Update project/index.html
- Update project/map.toon
- ... and 4 more files

## [0.1.97] - 2026-03-25

### Docs
- Update docs/CLI_USAGE.md
- Update docs/README.md
- Update examples/simple-3-tickets/README.md
- Update examples/todo-app-ts/README.md
- Update examples/todo-app-ts/prompts.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_executor_lifecycle.py
- Update tests/test_project_e2e.py
- Update tests/test_router.py
- Update tests/test_routing_status.py
- Update tests/test_tool_adapters.py
- Update tests/test_tools_api.py

### Other
- Update examples/cli_shell_scenario.sh
- Update examples/simple-3-tickets/run.sh
- Update examples/todo-app-ts/run.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- ... and 11 more files

## [0.1.96] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_executor_lifecycle.py
- Update tests/test_tool_adapters.py
- Update tests/test_tools_api.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 6 more files

## [0.1.95] - 2026-03-25

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_executor_lifecycle.py
- Update tests/test_tool_adapters.py
- Update tests/test_tools_api.py

### Other
- Update examples/todo-app-ts/tickets.json
- Update examples/todo-app-ts/verify.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 9 more files

## [0.1.94] - 2026-03-24

### Docs
- Update TODO.md
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/test_tools_api.py

### Other
- Update .gitignore
- Update examples/todo-app-ts/run.sh
- Update examples/todo-app-ts/verify.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- ... and 11 more files

## [0.1.93] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/context.md

### Other
- Update examples/todo-app-ts/run.sh
- Update examples/todo-app-ts/verify.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 8 more files

## [0.1.92] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_tool_adapters.py
- Update tests/test_tools_registry.py

### Other
- Update examples/todo-app-ts/run.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 8 more files

## [0.1.91] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_tools_api.py
- Update tests/test_tools_registry.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 7 more files

## [0.1.90] - 2026-03-24

### Docs
- Update TODO.md
- Update examples/todo-app-ts/templates/README.md

### Other
- Update examples/todo-app-ts/run.sh
- Update examples/todo-app-ts/templates/.gitignore
- Update examples/todo-app-ts/templates/commands.test.ts
- Update examples/todo-app-ts/templates/commands.ts
- Update examples/todo-app-ts/templates/format.ts
- Update examples/todo-app-ts/templates/index.ts
- Update examples/todo-app-ts/templates/package.json
- Update examples/todo-app-ts/templates/store.test.ts
- Update examples/todo-app-ts/templates/store.ts
- Update examples/todo-app-ts/templates/tsconfig.json
- ... and 6 more files

## [0.1.89] - 2026-03-24

### Docs
- Update CONTRIBUTING.md
- Update TODO.md
- Update docs/CLI_USAGE.md
- Update docs/README.md
- Update examples/todo-app-ts/prompts.md
- Update project/README.md
- Update project/context.md

### Other
- Update examples/todo-app-ts/run.sh
- Update examples/todo-app-ts/tickets.json
- Update examples/todo-app-ts/verify.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- ... and 12 more files

## [0.1.88] - 2026-03-24

### Docs
- Update docs/README.md
- Update examples/todo-app-ts/README.md
- Update examples/todo-app-ts/spec.md
- Update project/README.md
- Update project/context.md

### Other
- Update example.txt
- Update examples/cli_shell_scenario.sh
- Update examples/todo-app-ts/run.sh
- Update examples/todo-app-ts/verify.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- ... and 11 more files

## [0.1.87] - 2026-03-24

### Docs
- Update CHANGELOG.md
- Update TODO/proxym-audit-report.md
- Update docs/API.md
- Update docs/CLI_USAGE.md

### Test
- Update test_tickets.py

### Other
- Update services/vscode/entrypoint.sh

## [0.1.86] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_domain_cqrs.py
- Update tests/test_tools_api.py
- Update tests/test_users_persistence.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.json
- Update project/analysis.toon
- Update project/analysis.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- ... and 13 more files

## [0.1.85] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update frontend/dashboard-sse-service.js
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 17 more files

## [0.1.84] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/test_dashboard_api.py

### Other
- Update frontend/dashboard-sse-service.js
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 19 more files

## [0.1.83] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_dashboard_integration.py
- Update tests/test_tools_api.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 16 more files

## [0.1.82] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/test_cli.py
- Update tests/test_cli_coverage.py
- Update tests/test_diag_roo.py
- Update tests/test_domain_cqrs.py
- Update tests/test_project_e2e.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 17 more files

## [0.1.81] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 10 more files

## [0.1.80] - 2026-03-24

### Docs
- Update README.md
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update img.png
- Update img_1.png
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 9 more files

## [0.1.79] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/e2e/test_scenario_projects.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 8 more files

## [0.1.78] - 2026-03-24

### Other
- Update src/proxym/dashboard/components/accounts.jsx
- Update src/proxym/dashboard/components/home.jsx
- Update src/proxym/dashboard/components/projects.jsx
- Update src/proxym/dashboard/components/setup.jsx
- Update src/proxym/dashboard/components/tasks.jsx
- Update src/proxym/dashboard/components/users.jsx
- Update src/proxym/dashboard/panel.jsx
- Update utils/main.py
- Update validate_dispatch_table_refactoring.py
- Update validate_human_task_refactoring.py
- ... and 4 more files

## [0.1.77] - 2026-03-24

### Other
- Update frontend/dashboard.html
- Update src/proxym/dashboard/api.js
- Update src/proxym/dashboard/components/layout.jsx
- Update src/proxym/dashboard/components/projects.jsx
- Update src/proxym/dashboard/components/ui.jsx
- Update src/proxym/dashboard/hooks/useDashboardData.js
- Update src/proxym/dashboard/panel.jsx

## [0.1.76] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 7 more files

## [0.1.75] - 2026-03-24

### Docs
- Update CHANGELOG.md
- Update README.md
- Update TODO/proxym-audit-report.md
- Update docs/API.md
- Update docs/CLI_USAGE.md
- Update docs/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_dashboard_integration.py
- Update tests/test_router.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/examples/cli_test.sh
- Update project/flow.mmd
- Update project/flow.png
- ... and 14 more files

## [0.1.74] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_dashboard_api.py
- Update tests/test_dashboard_integration.py
- Update tests/test_project_e2e.py
- Update tests/test_sqlite_persistence.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/analysis.yaml
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- ... and 10 more files

## [0.1.73] - 2026-03-24

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/e2e/test_new_features.py
- Update tests/test_dashboard_integration.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 10 more files

## [0.1.72] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 9 more files

## [0.1.71] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 18 more files

## [0.1.70] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_dashboard_api.py
- Update tests/test_tools_api.py
- Update tests/test_users_git_fallback.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 18 more files

## [0.1.69] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 12 more files

## [0.1.68] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_dashboard_api.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 15 more files

## [0.1.67] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 11 more files

## [0.1.66] - 2026-03-23

### Other
- Update frontend/dashboard.html
- Update src/proxym/dashboard/panel.jsx

## [0.1.65] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 12 more files

## [0.1.64] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 8 more files

## [0.1.63] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 7 more files

## [0.1.62] - 2026-03-23

### Other
- Update tmp_python_validation.txt
- Update toon/validation.txt
- Update utils/validation_common.py
- Update validate_human_task_refactoring.py
- Update validate_refactoring.py
- Update validate_tools_panel_refactoring.py

## [0.1.61] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/examples/quickstart.py
- Update project/flow.mmd
- ... and 8 more files

## [0.1.60] - 2026-03-23

### Docs
- Update TICKET_DETAIL_REFACTORING_COMPLETE.md
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 15 more files

## [0.1.59] - 2026-03-23

### Docs
- Update TICKET_DETAIL_REFACTORING_COMPLETE.md
- Update TOOLS_PANEL_REFACTORING_COMPLETE.md
- Update docs/README.md

### Other
- Update project.sh
- Update project/duplication.toon
- Update src/proxym/dashboard/components/tickets/TicketBasicInfo.jsx
- Update src/proxym/dashboard/components/tickets/TicketComments.jsx
- Update src/proxym/dashboard/components/tickets/TicketDetailPanelRefactored.jsx
- Update src/proxym/dashboard/components/tickets/TicketExecutionEvidence.jsx
- Update src/proxym/dashboard/components/tickets/TicketProjectArtifacts.jsx
- Update src/proxym/dashboard/components/tickets/TicketRealizationTimeline.jsx
- Update src/proxym/dashboard/components/tools/ToolsDispatch.jsx
- Update src/proxym/dashboard/components/tools/ToolsJobQueue.jsx
- ... and 4 more files

## [0.1.58] - 2026-03-23

### Docs
- Update TASKS_PANEL_REFACTORING_COMPLETE.md
- Update docs/README.md
- Update project/README.md

### Other
- Update project.sh
- Update project/analysis.json
- Update project/analysis.yaml
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.png
- Update project/index.html
- Update project/project.toon
- Update project/prompt.txt
- Update src/proxym/dashboard/components/tasks/TasksBoard.jsx
- ... and 6 more files

## [0.1.57] - 2026-03-23

### Docs
- Update CURRENT_STATUS_REPORT.md
- Update DISPATCH_TABLE_REFACTORING_COMPLETE.md
- Update REFACTORING_PROGRESS_UPDATE.md
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_tool_health.py

### Other
- Update project.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/compact_flow.mmd
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.toon
- Update project/index.html
- ... and 24 more files

## [0.1.56] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 7 more files

## [0.1.55] - 2026-03-23

### Docs
- Update REFACTORING_EXECUTION_SUMMARY.md
- Update REFACTORING_GUIDE.md
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update test_refactoring.py

### Other
- Update project.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 11 more files

## [0.1.54] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 17 more files

## [0.1.53] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/e2e/test_new_features.py
- Update tests/test_dashboard_api.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 6 more files

## [0.1.52] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/gui/test_gui_base.py
- Update tests/test_dashboard.py
- Update tests/test_dashboard_api.py

### Other
- Update .toonignore
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 13 more files

## [0.1.51] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_tools_api.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 11 more files

## [0.1.50] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/context.md

### Test
- Update tests/test_dashboard_api.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 7 more files

## [0.1.49] - 2026-03-23

### Docs
- Update docs/API.md
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_tickets_milestones.py
- Update tests/test_tickets.py
- Update tests/test_tickets_api.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.toon
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 9 more files

## [0.1.48] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/e2e/test_new_features.py
- Update tests/test_dashboard_api.py
- Update tests/test_dashboard_integration.py

### Other
- Update frontend/dashboard.html
- Update project.sh
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/duplication.json
- Update project/evolution.toon
- ... and 9 more files

## [0.1.47] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_dashboard_api.py
- Update tests/test_dashboard_integration.py

### Other
- Update Makefile
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 13 more files

## [0.1.46] - 2026-03-23

### Docs
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_dashboard_api.py
- Update tests/test_dashboard_integration.py
- Update tests/test_tickets_api.py
- Update tests/test_tools_api.py
- Update tests/test_tools_registry.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 12 more files

## [0.1.45] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_cli.py
- Update tests/test_dashboard_api.py
- Update tests/test_executor.py
- Update tests/test_executor_lifecycle.py
- Update tests/test_tickets_api.py
- Update tests/test_tool_adapters.py
- Update tests/test_tools_api.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 14 more files

## [0.1.44] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/test_tickets_api.py
- Update tests/test_tools_api.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 8 more files

## [0.1.43] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_executor.py
- Update tests/test_tools_registry.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 7 more files

## [0.1.42] - 2026-03-23

### Test
- Update tests/conftest.py
- Update tests/test_tools_registry.py

### Other
- Update src/proxym/dashboard/components/tools.jsx

## [0.1.41] - 2026-03-23

### Test
- Update tests/test_tool_health.py

### Other
- Update src/proxym/dashboard/components/models.jsx
- Update src/proxym/dashboard/components/projects.jsx
- Update src/proxym/dashboard/components/tasks.jsx
- Update src/proxym/dashboard/components/tickets.jsx
- Update src/proxym/dashboard/components/tools.jsx

## [0.1.40] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/conftest.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 7 more files

## [0.1.39] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/e2e/test_scenario_cli_parity.py

### Other
- Update .env.example
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 12 more files

## [0.1.38] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_tools_registry.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 9 more files

## [0.1.37] - 2026-03-23

### Docs
- Update docs/CLI_USAGE.md
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/e2e/conftest.py
- Update tests/gui/test_gui_voice_diag.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 10 more files

## [0.1.36] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/e2e/test_scenario_projects.py
- Update tests/test_dashboard_integration.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 9 more files

## [0.1.35] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/e2e/conftest.py
- Update tests/e2e/test_scenario_cli_parity.py
- Update tests/e2e/test_scenario_error_recovery.py
- Update tests/e2e/test_scenario_ticket_lifecycle.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 9 more files

## [0.1.34] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/context.md

### Test
- Update tests/e2e/conftest.py
- Update tests/e2e/test_scenario_error_recovery.py
- Update tests/e2e/test_scenario_observability.py
- Update tests/e2e/test_scenario_projects.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/dashboard.html
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- Update project/index.html
- Update project/map.toon
- Update project/project.toon
- ... and 6 more files

## [0.1.33] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/e2e/__init__.py
- Update tests/e2e/conftest.py
- Update tests/e2e/test_scenario_cli_parity.py
- Update tests/e2e/test_scenario_error_recovery.py
- Update tests/e2e/test_scenario_multi_tool.py
- Update tests/e2e/test_scenario_observability.py
- Update tests/e2e/test_scenario_projects.py
- Update tests/e2e/test_scenario_ticket_lifecycle.py
- Update tests/e2e/test_scenario_tool_execution.py
- ... and 7 more files

### Other
- Update Makefile
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 6 more files

## [0.1.32] - 2026-03-23

### Docs
- Update README.md
- Update docs/README.md
- Update project/context.md

### Test
- Update tests/test_project_e2e.py

### Other
- Update .env.example
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/dashboard.html
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- Update project/index.html
- ... and 11 more files

## [0.1.31] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_repair_agent.py
- Update tests/test_tool_adapters.py
- Update tests/test_tools_api.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 5 more files

## [0.1.30] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_projects.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 9 more files

## [0.1.29] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_executor.py
- Update tests/test_observability.py
- Update tests/test_prompt_builder.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 5 more files

## [0.1.28] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_tools_registry.py

### Other
- Update .env.example
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- ... and 7 more files

## [0.1.27] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_accounts.py
- Update tests/gui/test_gui_components.py
- Update tests/gui/test_gui_navigation.py
- Update tests/gui/test_gui_voice_diag.py
- Update tests/gui/test_gui_vscode.py
- Update tests/test_dashboard_gui.py
- Update tests/test_dashboard_integration.py
- Update tests/test_dashboard_performance.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 8 more files

## [0.1.26] - 2026-03-23

### Test
- Update tests/test_tool_health.py

## [0.1.25] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_dashboard_api.py
- Update tests/test_project_e2e.py
- Update tests/test_tickets_api.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 6 more files

## [0.1.24] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/conftest.py
- Update tests/test_api_completions.py
- Update tests/test_dashboard.py
- Update tests/test_e2e.py
- Update tests/test_lifecycle.py
- Update tests/test_router.py
- Update tests/test_routing_status.py
- Update tests/test_tool_health.py
- Update tests/test_vm_console_endpoint.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 5 more files

## [0.1.23] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 4 more files

## [0.1.22] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_project_e2e.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 6 more files

## [0.1.21] - 2026-03-23

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_project_e2e.py
- Update tests/test_tickets.py
- Update tests/test_tickets_api.py

### Other
- Update Makefile
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 11 more files

## [0.1.20] - 2026-03-23

### Docs
- Update README.md
- Update docs/DASHBOARD_VOICE_NOVNC.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_routing_status.py
- Update tests/test_vm_console_endpoint.py

### Other
- Update Makefile
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 10 more files

## [0.1.19] - 2026-03-22

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 6 more files

## [0.1.18] - 2026-03-22

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_base.py
- Update tests/gui/test_gui_voice_diag.py
- Update tests/test_dashboard_api.py
- Update tests/test_dashboard_integration.py

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 8 more files

## [0.1.17] - 2026-03-22

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- ... and 10 more files

## [0.1.16] - 2026-03-22

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Test
- Update tests/gui/test_gui_vscode.py

### Other
- Update .toonignore
- Update TODO/conftest.py
- Update TODO/pytest.ini
- Update TODO/test_vscode_gui.py
- Update frontend/dashboard.html
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- ... and 17 more files

## [0.1.15] - 2026-03-22

### Test
- Update tests/test_lifecycle.py
- Update tests/test_vm_config.py
- Update tests/test_vscode.py

### Other
- Update .env.example
- Update .toonignore
- Update Makefile
- Update frontend/dashboard.html
- Update services/vscode/Dockerfile
- Update services/vscode/entrypoint.sh
- Update services/vscode/login.html
- Update src/proxym/dashboard/components/accounts.jsx
- Update src/proxym/dashboard/components/layout.jsx
- Update src/proxym/dashboard/components/logs.jsx
- ... and 6 more files

## [0.1.14] - 2026-03-22

### Docs
- Update docs/README.md
- Update docs/VM_FIXLOG.md
- Update docs/open-webui-tools/proxym_tools.py
- Update project/README.md
- Update project/context.md

### Test
- Update tests/test_chat.py
- Update tests/test_dsl.py
- Update tests/test_self_mcp.py

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 8 more files

## [0.1.13] - 2026-03-22

### Other
- Update src/proxym/dashboard/panel.jsx

## [0.1.12] - 2026-03-21

### Docs
- Update docs/README.md

### Test
- Update tests/conftest.py
- Update tests/test_dashboard_integration.py

## [0.1.11] - 2026-03-21

### Other
- Update src/proxym/dashboard/hooks/useDashboardData.js

## [0.1.10] - 2026-03-21

### Docs
- Update docs/README.md
- Update project/README.md
- Update project/context.md

### Other
- Update project/analysis.toon
- Update project/calls.mmd
- Update project/calls.png
- Update project/compact_flow.mmd
- Update project/compact_flow.png
- Update project/dashboard.html
- Update project/evolution.toon
- Update project/flow.mmd
- Update project/flow.png
- Update project/flow.toon
- ... and 5 more files

## [0.1.9] - 2026-03-21

### Docs
- Update docs/README.md
- Update project/README.md

### Test
- Update tests/test_dashboard_live.py
- Update tests/test_dashboard_new.py

### Other
- Update .toonignore
- Update frontend/dashboard.html
- Update frontend/proxym-dashboard.jsx
- Update project/analysis.json
- Update project/analysis.yaml
- Update project/calls.png
- Update project/evolution.toon
- Update project/flow.png
- Update project/index.html
- Update project/project.toon
- ... and 4 more files

## [0.1.8] - 2026-03-21

### Docs
- Update docs/README.md
- Update project/CONTRIBUTING.md
- Update project/README.md
- Update project/api-changelog.md
- Update project/api.md
- Update project/architecture.md
- Update project/configuration.md
- Update project/context.md
- Update project/coverage.md
- Update project/dependency-graph.md
- ... and 2 more files

### Test
- Update tests/test_context.py
- Update tests/test_dashboard_live.py
- Update tests/test_mcp.py

### Other
- Update .code2docs.api_snapshot.json
- Update .env.example
- Update Makefile
- Update frontend/dashboard.html
- Update frontend/proxym-dashboard.jsx
- Update project/analysis.json
- Update project/analysis.toon
- Update project/analysis.yaml
- Update project/calls.mmd
- Update project/calls.png
- ... and 16 more files

## [0.1.7] - 2026-03-21

### Docs
- Update README.md
- Update docs/README.md

### Test
- Update tests/test_browser_profiles.py
- Update tests/test_clonebox_adapter.py
- Update tests/test_dashboard_live.py

### Other
- Update src/proxym/virt/profiles/browser.clonebox.yaml
- Update src/proxym/virt/profiles/cursor.clonebox.yaml
- Update src/proxym/virt/profiles/jetbrains.clonebox.yaml
- Update src/proxym/virt/profiles/vscode.clonebox.yaml
- Update src/proxym/virt/profiles/windsurf.clonebox.yaml

## [0.1.6] - 2026-03-21

### Test
- Update tests/test_dashboard_new.py

### Other
- Update frontend/dashboard.html
- Update frontend/proxym-dashboard.jsx

## [0.1.5] - 2026-03-21

### Docs
- Update README.md
- Update docs/README.md

### Test
- Update tests/test_dashboard_gui.py
- Update tests/test_dashboard_integration.py
- Update tests/test_dashboard_live.py
- Update tests/test_dashboard_new.py
- Update tests/test_dashboard_performance.py

### Other
- Update dashboard.html
- Update proxym-dashboard.jsx

## [0.1.4] - 2026-03-21

### Docs
- Update README.md

### Test
- Update tests/conftest.py
- Update tests/test_accounts.py
- Update tests/test_analyzer.py
- Update tests/test_dashboard.py
- Update tests/test_delta_buffer.py
- Update tests/test_e2e.py
- Update tests/test_router.py

## [0.1.3] - 2026-03-21

### Docs
- Update CHANGELOG.md
- Update README.md

### Other
- Update Dockerfile.jetson
- Update docker-compose.prod.yml
- Update proxym-dashboard.jsx
- Update quadlet/ollama.container
- Update quadlet/proxym.container
- Update quadlet/proxym.network
- Update quadlet/redis.container
- Update scripts/jetson-entrypoint.sh
- Update scripts/setup.sh
- Update src/proxym/dashboard/panel.jsx
- ... and 1 more files

## [0.1.2] - 2026-03-21

## [0.1.1] - 2026-03-21

### Docs
- Update README.md

### Test
- Update tests/conftest.py
- Update tests/test_accounts.py
- Update tests/test_analyzer.py
- Update tests/test_dashboard.py
- Update tests/test_delta_buffer.py
- Update tests/test_e2e.py
- Update tests/test_router.py

### Other
- Update .env.example
- Update .gitignore
- Update Dockerfile.jetson
- Update proxym-dashboard.jsx
- Update docker-compose.prod.yml
- Update project.sh
- Update quadlet/proxym.container
- Update quadlet/proxym.network
- Update quadlet/ollama.container
- Update quadlet/redis.container
- ... and 4 more files

