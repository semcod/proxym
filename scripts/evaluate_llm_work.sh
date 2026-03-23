#!/bin/bash
# scripts/evaluate_llm_work.sh — Automatyczna ocena pracy LLM
# Uruchom: bash scripts/evaluate_llm_work.sh

set -uo pipefail
cd "$(dirname "$0")/.."

PASS=0; FAIL=0; SKIP=0

check() {
  local name="$1"; shift
  if eval "$@" >/dev/null 2>&1; then
    echo "  ✅ $name"
    PASS=$((PASS+1))
  else
    echo "  ❌ $name"
    FAIL=$((FAIL+1))
  fi
}

skip() {
  echo "  ⏭️  $1 (skipped: $2)"
  SKIP=$((SKIP+1))
}

PY="PYTHONPATH=src python3"

echo "=== Poziom 1: Pliki istnieją ==="
check "projects/__init__.py"         "test -s src/proxym/projects/__init__.py"
check "tools/__init__.py"            "test -s src/proxym/tools/__init__.py"
check "tools/adapters.py"            "test -s src/proxym/tools/adapters.py"
check "tools/executor.py"            "test -s src/proxym/tools/executor.py"
check "observability/__init__.py"    "test -s src/proxym/observability/__init__.py"
check "observability/watchdog.py"    "test -s src/proxym/observability/watchdog.py"
check "observability/repair_agent.py" "test -s src/proxym/observability/repair_agent.py"
check "dashboard/_projects_api.py"   "test -s src/proxym/dashboard/_projects_api.py"
check "dashboard/_tools_api.py"      "test -s src/proxym/dashboard/_tools_api.py"
check "dashboard/_tickets_api.py"    "test -s src/proxym/dashboard/_tickets_api.py"

echo ""
echo "=== Poziom 2: Import działa ==="
check "import proxym"                 "$PY -c 'import proxym'"
check "import proxym.projects"        "$PY -c 'from proxym.projects import ProjectRegistry'"
check "import proxym.tools"           "$PY -c 'from proxym.tools import ToolRegistry'"
check "import proxym.tools.executor"  "$PY -c 'from proxym.tools.executor import ToolExecutor'"
check "import proxym.tools.adapters"  "$PY -c 'from proxym.tools.adapters import AiderAdapter'"
check "import proxym.observability"   "$PY -c 'from proxym.observability import log_call'"
check "import proxym.observability.watchdog" "$PY -c 'from proxym.observability.watchdog import HealthWatchdog'"
check "import proxym.observability.repair_agent" "$PY -c 'from proxym.observability.repair_agent import RepairAgent'"
check "import proxym.main (FastAPI)"  "$PY -c 'from proxym.main import app; assert len(app.routes) > 10'"
check "all modules import"           "$PY -c '
import importlib, pkgutil, sys
sys.path.insert(0, \"src\")
errs = []
for info in pkgutil.walk_packages([\"src/proxym\"], prefix=\"proxym.\"):
    try: importlib.import_module(info.name)
    except Exception as e: errs.append(str(e))
assert not errs, errs
'"

echo ""
echo "=== Poziom 3: Testy jednostkowe ==="
PYTEST="$PY -m pytest -x -q"
check "test_projects.py"       "$PYTEST tests/test_projects.py"
check "test_executor.py"       "$PYTEST tests/test_executor.py"
check "test_observability.py"  "$PYTEST tests/test_observability.py"
check "test_repair_agent.py"   "$PYTEST tests/test_repair_agent.py"
check "test_tool_adapters.py"  "$PYTEST tests/test_tool_adapters.py"
check "test_tools_api.py"      "$PYTEST tests/test_tools_api.py"
check "test_tools_registry.py" "$PYTEST tests/test_tools_registry.py"
check "test_prompt_builder.py" "$PYTEST tests/test_prompt_builder.py"
check "test_tickets.py"        "$PYTEST tests/test_tickets.py"
check "test_tickets_api.py"    "$PYTEST tests/test_tickets_api.py"
check "test_cli_coverage.py"   "$PYTEST tests/test_cli_coverage.py"
check "test_project_e2e.py"    "$PYTEST tests/test_project_e2e.py"
check "e2e scenarios (all)"    "$PYTEST tests/e2e/"

echo ""
echo "=== Poziom 4: REST API (jeśli serwer działa) ==="
if curl -sf http://localhost:4000/health >/dev/null 2>&1; then
  check "GET /health"               "curl -sf http://localhost:4000/health"
  check "GET /v1/models"            "curl -sf http://localhost:4000/v1/models"
  check "GET /dashboard"            "curl -sf http://localhost:4000/dashboard"
  check "GET /dashboard/projects"   "curl -sf http://localhost:4000/dashboard/projects"
  check "GET /dashboard/tickets"    "curl -sf http://localhost:4000/dashboard/tickets"
  check "GET /dashboard/tools"      "curl -sf http://localhost:4000/dashboard/tools"
  check "GET /observability/health-summary" "curl -sf -H 'Authorization: Bearer sk-proxy-local-dev' http://localhost:4000/observability/health-summary"
else
  skip "REST API tests" "server not running (start with: make up)"
fi

echo ""
echo "=== Analiza jakości ==="
# Stub tests count
STUBS=$(grep -rn '^\s*pass\s*$' tests/ --include="*.py" | grep -v __pycache__ | grep -v conftest | wc -l)
echo "  📊 Stub tests (pass only): $STUBS"

# Total test count
TOTAL=$($PY -m pytest tests/ --collect-only -q --ignore=tests/gui/ 2>/dev/null | tail -1 | grep -oP '\d+ test' | grep -oP '\d+' || echo "?")
echo "  📊 Total tests collected: $TOTAL"

echo ""
echo "================================"
echo "  PASS: $PASS  FAIL: $FAIL  SKIP: $SKIP"
if [ $((PASS+FAIL)) -gt 0 ]; then
  echo "  Score: $PASS / $((PASS+FAIL)) ($(( PASS * 100 / (PASS+FAIL) ))%)"
fi
echo "================================"

if [ $FAIL -gt 0 ]; then
  echo ""
  echo "  ⚠️  $FAIL checks failed."
  echo "  Run failed checks individually with -v for details."
  exit 1
fi
