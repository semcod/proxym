# Makefile — proxym + VS Code Web
# Użycie: make <cel>

.PHONY: help setup up down restart logs vscode proxym build clean dev

# ── Domyślny cel ─────────────────────────────────────────────
help:
	@echo ""
	@echo "  proxym + VS Code Web"
	@echo "  ════════════════════"
	@echo "  make setup      — pierwsze uruchomienie (kopiuje .env)"
	@echo "  make up         — uruchom wszystkie usługi"
	@echo "  make down       — zatrzymaj wszystkie usługi"
	@echo "  make restart    — restart wszystkich usług"
	@echo "  make build      — przebuduj obrazy Docker"
	@echo "  make logs       — logi wszystkich usług"
	@echo "  make vscode     — logi tylko VS Code"
	@echo "  make proxym     — logi tylko proxym"
	@echo "  make clean      — usuń kontenery i wolumeny (!)"
	@echo "  make dev        — uruchom z redis + open-webui"
	@echo ""
	@echo "  Dostęp:"
	@echo "  VS Code Web:   http://localhost:$$(grep VSCODE_PORT .env 2>/dev/null | cut -d= -f2 || echo 8080)"
	@echo "  proxym API:    http://localhost:$$(grep PROXYM_PORT .env 2>/dev/null | cut -d= -f2 || echo 4000)"
	@echo "  proxym UI:     http://localhost:$$(grep PROXYM_PORT .env 2>/dev/null | cut -d= -f2 || echo 4000)/dashboard"
	@echo ""

# ── Setup — pierwsze uruchomienie ────────────────────────────
setup:
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✅ Utworzono .env z .env.example"; \
		echo "⚠️  Wypełnij klucze API w .env, potem uruchom: make up"; \
	else \
		echo "ℹ️  .env już istnieje"; \
	fi

# ── Uruchomienie ─────────────────────────────────────────────
up: _check-env
	docker compose up -d
	@echo ""
	@echo "✅ Usługi uruchomione:"
	@echo "   VS Code Web → http://localhost:$$(grep VSCODE_PORT .env | cut -d= -f2 || echo 8080)"
	@echo "   proxym      → http://localhost:$$(grep PROXYM_PORT .env | cut -d= -f2 || echo 4000)"
	@echo "   Dashboard   → http://localhost:$$(grep PROXYM_PORT .env | cut -d= -f2 || echo 4000)/dashboard"

# Uruchom z pełnym stackiem (Redis + Open WebUI)
dev: _check-env
	docker compose --profile redis --profile webui up -d
	@echo "✅ Pełny stack uruchomiony (+ Redis + Open WebUI na :3000)"

down:
	docker compose --profile redis --profile webui down

restart:
	docker compose --profile redis --profile webui restart

# ── Budowanie ─────────────────────────────────────────────────
build:
	docker compose build --no-cache

build-vscode:
	docker compose build --no-cache vscode

# ── Logi ─────────────────────────────────────────────────────
logs:
	docker compose logs -f --tail=50

vscode:
	docker compose logs -f --tail=100 vscode

proxym:
	docker compose logs -f --tail=100 proxym

# ── Status ────────────────────────────────────────────────────
status:
	@echo "=== Kontenery ==="
	@docker compose ps
	@echo ""
	@echo "=== Health ==="
	@curl -sf http://localhost:$$(grep PROXYM_PORT .env 2>/dev/null | cut -d= -f2 || echo 4000)/health \
		| python3 -m json.tool 2>/dev/null || echo "proxym niedostępny"

# ── Czyszczenie ──────────────────────────────────────────────
clean:
	@echo "⚠️  Usuwa kontenery I wolumeny. Stracisz dane! (Ctrl+C aby anulować)"
	@sleep 3
	docker compose --profile redis --profile webui down -v --remove-orphans
	docker image rm proxym-vscode proxym 2>/dev/null || true

# ── Wewnętrzne ────────────────────────────────────────────────
_check-env:
	@if [ ! -f .env ]; then \
		echo "❌ Brak pliku .env — uruchom: make setup"; \
		exit 1; \
	fi
	@if grep -q "sk-ant-\.\.\." .env 2>/dev/null; then \
		echo "⚠️  Wypełnij klucze API w .env (nadal masz placeholdery)"; \
	fi
