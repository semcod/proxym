---
title: "proxym + VS Code Web: kompletna usługa z Roo Code, auto-konfiguracją i .env"
date: 2026-03-22
status: draft
tags: [proxym, vscode, code-server, roocode, docker, automatyzacja]
project: proxym
---

# VS Code Web jako usługa proxym — demo z predefiniowaną konfiguracją

## Co i dlaczego

Zamiast tłumaczyć jak skonfigurować Roo Code ręcznie, proxym teraz dostarcza **gotową usługę VS Code Web** — uruchamia się jedną komendą, otwierasz w przeglądarce i od razu masz asystenta AI skonfigurowanego z routingiem modeli. Zero klikania w ustawieniach.

```
make setup   # kopiuje .env.example → .env
nano .env    # wpisujesz klucze API
make up      # uruchamia wszystko
# → http://localhost:8080 — VS Code gotowy, Roo Code połączony z proxym
```

---

## Architektura

```
Host (przeglądarka)
    ↓ http://localhost:8080
┌──────────────────────────────────────────────────────┐
│  VS Code Web (code-server)                           │
│  kontener: proxym-vscode                            │
│                                                      │
│  Roo Code → http://proxym:4000/v1 (API Base)        │
│  Continue.dev → http://proxym:4000/v1               │
│                                                      │
│  /home/coder/project  ←── virtiofs/bind mount       │
│                            ↕ z hosta (VSCODE_PROJECT_PATH)
└──────────────────────────────────────────────────────┘
                ↓ Docker network: proxym-net
┌──────────────────────────────────────────────────────┐
│  proxym (code-server → http://proxym:4000)          │
│  kontener: proxym                                    │
│                                                      │
│  Router: cheap/balanced/premium/free/local          │
│  → Anthropic, OpenRouter, Google, Ollama            │
└──────────────────────────────────────────────────────┘
```

Oba kontenery są w tej samej sieci Docker (`proxym-net`). VS Code widzi proxym po nazwie hosta `proxym`, nie po `localhost` — ważne dla kontenerów.

---

## Nowe pliki

```
services/
  vscode/
    Dockerfile         ← obraz bazowany na linuxserver/code-server
    entrypoint.sh      ← generuje settings.json z env vars przy starcie
    extensions.txt     ← lista 15 rozszerzeń instalowanych w czasie build
    README.md

docker-compose.yml     ← 4 usługi: proxym, vscode, redis*, open-webui*
Makefile               ← make up / down / logs / build / dev
.env.example           ← wszystkie zmienne z komentarzami
.gitignore             ← .env wykluczone
```

`*` — redis i open-webui uruchamiane przez profile: `make dev`

---

## Kluczowy mechanizm — `entrypoint.sh`

Zamiast hardkodować konfigurację w obrazie, `entrypoint.sh` generuje `settings.json` przy każdym starcie kontenera z aktualnych zmiennych środowiskowych:

```bash
# docker-compose.yml przekazuje zmienne do kontenera:
environment:
  PROXYM_API_BASE: http://proxym:4000/v1
  PROXYM_API_KEY:  ${PROXYM_MASTER_KEY}
  VSCODE_MODEL_CODE: balanced
  VSCODE_MODEL_ARCHITECT: free
  VSCODE_MODEL_DEBUG: cheap
```

```python
# entrypoint.sh (fragment Python):
settings = {
    "roo-cline.openAiBaseUrl": os.environ["PROXYM_API_BASE"],
    "roo-cline.openAiApiKey":  os.environ["PROXYM_API_KEY"],
    "roo-cline.modeApiConfigs": {
        "code":      {"openAiModelId": os.environ["VSCODE_MODEL_CODE"]},
        "architect": {"openAiModelId": os.environ["VSCODE_MODEL_ARCHITECT"]},
        "debug":     {"openAiModelId": os.environ["VSCODE_MODEL_DEBUG"]},
        ...
    },
}
```

**Zaleta:** Zmiana modelu w `.env` + `make restart` = nowa konfiguracja. Bez rebuildu, bez otwierania UI.

**Ochrona:** Jeśli użytkownik zmienił coś ręcznie w VS Code, `entrypoint.sh` nie nadpisuje ustawień jeśli `PROXYM_API_BASE` jest taki sam jak poprzednio.

---

## `.env` — wszystkie wartości w jednym miejscu

```bash
# Wymagane
ANTHROPIC_API_KEY=sk-ant-...       # lub OPENROUTER_API_KEY

# VS Code Web
VSCODE_PASSWORD=proxym-dev         # hasło do przeglądarki
VSCODE_PORT=8080                   # port
VSCODE_PROJECT_PATH=./             # katalog projektu z hosta

# Routing modeli (aliasy → proxym)
VSCODE_MODEL_CODE=balanced         # Code mode → Sonnet 4.6
VSCODE_MODEL_ARCHITECT=free        # Architect mode → Gemini 2.5 Pro (darmowy)
VSCODE_MODEL_DEBUG=cheap           # Debug mode → Haiku 4.5
VSCODE_MODEL_ASK=free              # Ask mode → Gemini Flash (darmowy)
VSCODE_MODEL_OPUS=premium          # Opus mode → Opus 4.6
```

Zmiana modelu na droższy w jednym miejscu:
```bash
VSCODE_MODEL_CODE=premium   # Code mode → Opus 4.6
make restart
```

---

## Preinstalowane rozszerzenia

Rozszerzenia są instalowane **podczas budowania obrazu** (`docker compose build`), nie przy każdym starcie. Pierwszy start jest szybki.

| Rozszerzenie | Rola |
|---|---|
| `RooVetterinary.roo-cline` | **Główny asystent AI** — połączony z proxym |
| `Continue.continue` | Alternatywny asystent + tab-autocomplete |
| `ms-python.python` + `pylance` | Python IDE |
| `charliermarsh.ruff` | Linter + formatter (szybszy niż Black) |
| `eamodio.gitlens` | Zaawansowane git (blame, history, compare) |
| `mhutchie.git-graph` | Wizualizacja historii git |
| `humao.rest-client` | Testowanie endpointów `.http` |
| `redhat.vscode-yaml` | YAML z podpowiedziami |
| `tamasfe.even-better-toml` | `pyproject.toml` |
| `mikestead.dotenv` | Podświetlanie `.env` |
| `usernamehw.errorlens` | Błędy wyświetlane inline |
| `PKief.material-icon-theme` | Ikony plików |

Dodawanie nowego rozszerzenia:
```bash
echo "publisher.extension-id" >> services/vscode/extensions.txt
make build-vscode   # przebuduj tylko obraz VS Code
make restart
```

---

## Tryby Roo Code w demo

Po otwarciu VS Code Web (http://localhost:8080):

1. Kliknij ikonę Roo Code w lewym panelu (robot 🤖)
2. Wybierz tryb w górnej liście:

| Tryb | Kiedy używać | Model (domyślnie) |
|------|-------------|-------------------|
| 💻 Code | Implementacja, edycja kodu | Sonnet 4.6 (`balanced`) |
| 🏗️ Architect | Planowanie, analiza architektury | Gemini 2.5 Pro (`free`) |
| 🪲 Debug | Diagnoza błędów | Haiku 4.5 (`cheap`) |
| ❓ Ask | Pytania o kod | Gemini Flash (`free`) |
| ⚡ Opus | Złożone refaktoryzacje | Opus 4.6 (`premium`) |

3. Napisz: `@project/ przeanalizuj strukturę tego projektu`

proxym automatycznie routuje request do właściwego modelu.

---

## Uruchomienie z pełnym stackiem

```bash
# Podstawowe (proxym + VS Code):
make up

# Z Redis (semantic cache - oszczędza 20-40% kosztów):
make dev
# → uruchamia też Redis na :6379 i Open WebUI na :3000

# Sprawdź status:
make status
# → pokazuje działające kontenery + health proxym

# Logi VS Code w czasie rzeczywistym:
make vscode

# Zmiana konfiguracji:
nano .env          # edytuj
make restart       # zastosuj
```

---

## Montowanie różnych projektów

```bash
# Projekt A:
VSCODE_PROJECT_PATH=/home/user/github/projekt-a
make restart

# Projekt B:
VSCODE_PROJECT_PATH=/home/user/github/projekt-b
make restart

# Wiele instancji (różne porty):
# docker-compose.override.yml:
services:
  vscode:
    ports: ["8081:8080"]
    environment:
      VSCODE_PROJECT_PATH: /home/user/github/projekt-b
```

---

## Co dalej — integracja z proxym VM

Obecna implementacja to usługa Docker — działa na hoście bezpośrednio. Następny krok to integracja z `VMOrchestrator`:

```bash
# Docelowo:
proxym vm create --tool vscode-web --project proxym
# → tworzy KVM z code-server, konfiguruje przez cloud-init,
#   montuje ~/github/proxym przez virtiofs
```

Profil `vscode-web.clonebox.yaml` będzie używał tych samych zmiennych co `.env`, ale cloud-init wstrzyknie je bezpośrednio do VM zamiast przez Docker.

---

## Zmiany w kodzie proxym (wymagane)

### 1. `src/proxym/config.py` — dodaj zmienne VS Code

```python
class Settings(BaseSettings):
    # ... istniejące pola ...

    # VS Code Web
    vscode_enabled: bool = False
    vscode_port: int = 8080
    vscode_project_path: str = "./"
    vscode_password: str = "proxym-dev"
```

### 2. `src/proxym/cli/system.py` — komenda `proxym vscode`

```python
@cli.group()
def vscode():
    """Zarządzaj usługą VS Code Web."""

@vscode.command("start")
def vscode_start():
    """Uruchom VS Code Web (docker compose up vscode)."""
    subprocess.run(["docker", "compose", "up", "-d", "vscode"])

@vscode.command("stop")
def vscode_stop():
    """Zatrzymaj VS Code Web."""
    subprocess.run(["docker", "compose", "stop", "vscode"])

@vscode.command("open")
def vscode_open():
    """Otwórz VS Code Web w przeglądarce."""
    settings = get_settings()
    url = f"http://localhost:{settings.vscode_port}"
    webbrowser.open(url)
```

Użycie:
```bash
proxym vscode start
proxym vscode open   # otwiera http://localhost:8080 w przeglądarce
proxym vscode stop
```
