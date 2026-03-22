# services/vscode/Dockerfile
#
# VS Code Web (code-server) z preinstalowanymi rozszerzeniami proxym:
#   - Roo Code (asystent AI)
#   - Continue.dev (alternatywny asystent)
#   - Python, Pylance, Ruff (backend)
#   - GitLens, Git Graph (git)
#   - REST Client (testowanie API)
#   - YAML, TOML, dotenv (pliki konfiguracyjne)
#
# Bazowy obraz: linuxserver/code-server (aktywnie utrzymywany, bez root)

FROM lscr.io/linuxserver/code-server:latest

# ── Metadane ────────────────────────────────────────────────
LABEL maintainer="proxym"
LABEL description="VS Code Web z preinstalowanym Roo Code i konfiguracją proxym"

# ── Zmienne środowiskowe z domyślnymi wartościami ────────────
# Wszystkie nadpisywalne przez .env / docker-compose
ENV PASSWORD=proxym-dev \
    SUDO_PASSWORD=proxym-dev \
    WORKSPACE_NAME=proxym \
    PROXYM_API_BASE=http://proxym:4000/v1 \
    PROXYM_API_KEY=sk-proxym-changeme \
    VSCODE_MODEL_CODE=balanced \
    VSCODE_MODEL_ARCHITECT=free \
    VSCODE_MODEL_DEBUG=cheap \
    VSCODE_MODEL_ASK=free \
    VSCODE_MODEL_OPUS=premium \
    # linuxserver/code-server wymaga PUID/PGID
    PUID=1000 \
    PGID=1000 \
    TZ=Europe/Warsaw

# ── Kopiuj pliki konfiguracyjne ──────────────────────────────
COPY settings/        /defaults/config/data/User/
COPY extensions.txt   /tmp/extensions.txt
COPY entrypoint.sh    /entrypoint.sh

RUN chmod +x /entrypoint.sh

# ── Preinstaluj rozszerzenia w czasie budowania obrazu ───────
# Dzięki temu pierwszy start jest szybki — rozszerzenia nie pobierają się przy każdym uruchomieniu.
# Wynik trafia do wolumenu vscode-extensions przez linuxserver.
RUN code-server \
    --install-extension RooVetterinary.roo-cline \
    --install-extension Continue.continue \
    --install-extension ms-python.python \
    --install-extension ms-python.pylance \
    --install-extension charliermarsh.ruff \
    --install-extension eamodio.gitlens \
    --install-extension mhutchie.git-graph \
    --install-extension humao.rest-client \
    --install-extension redhat.vscode-yaml \
    --install-extension tamasfe.even-better-toml \
    --install-extension mikestead.dotenv \
    --install-extension PKief.material-icon-theme \
    --install-extension usernamehw.errorlens \
    --force \
    2>&1 | grep -E "(Installing|installed|error)" || true

EXPOSE 8080

# entrypoint.sh generuje settings.json z env vars, potem startuje code-server
ENTRYPOINT ["/entrypoint.sh"]
