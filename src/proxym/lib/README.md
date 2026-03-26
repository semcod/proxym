# Proxym Library API

Użycie proxym jako biblioteki Python **bez serwera HTTP**.

## Szybki start

```python
from proxym.lib import TicketManager, ToolRunner, LLMClient

# Tickets bezpośrednio
tickets = TicketManager()
ticket = tickets.create("Naprawić bug", type_="bug", priority="high")
tickets.comment(ticket.id, "aider", "Naprawione!")

# LLM bezpośrednio
llm = LLMClient(model="cheap")
response = llm.chat("Napisz funkcję hello() w Pythonie")
print(response.content)

# Uruchomienie toola
runner = ToolRunner()
result = runner.run("aider", "Napisz testy", files=["calc.py"])
```

## Moduły

### `TicketManager`

Zarządzanie ticketami bezpośrednio w bazie SQLite:

```python
from proxym.lib import TicketManager

tickets = TicketManager()  # Domyślna baza: ~/.local/share/proxym/proxym.sqlite

# CRUD
ticket = tickets.create("Task", type_="task", priority="medium")
ticket = tickets.get(ticket.id)
tickets.update(ticket.id, status="in_progress")
tickets.delete(ticket.id)

# Lista z filtrowaniem
all_tickets = tickets.list(status="todo", priority="high")

# Komentarze
tickets.comment(ticket.id, "user", "Komentarz")

# Przypisanie toola
tickets.assign_tool(ticket.id, "aider", model="cheap")
```

### `LLMClient`

Bezpośrednie wywoływanie LLM przez LiteLLM:

```python
from proxym.lib import LLMClient

llm = LLMClient(model="cheap")  # Aliasy: cheap, balanced, premium, local

# Prosty chat
response = llm.chat("Cześć!")
print(response.content)
print(response.input_tokens, response.output_tokens)

# Z system promptem
response = llm.chat(
    "Napisz kod",
    system="Jesteś programistą Python",
    temperature=0.5,
    max_tokens=500,
)

# Konwersacja
messages = [
    {"role": "system", "content": "Jesteś ekspertem"},
    {"role": "user", "content": "Jak zoptymalizować SQL?"},
]
response = llm.complete(messages)

# Streaming
for chunk in llm.stream("Napisz poemat"):
    print(chunk, end="")
```

### `ToolRunner`

Uruchamianie tooli bezpośrednio:

```python
from proxym.lib import ToolRunner

runner = ToolRunner()

# Lista tooli
tools = runner.list_tools()
for tool in tools:
    print(tool["name"], tool["available"])

# Uruchomienie synchroniczne
result = runner.run(
    tool="aider",
    prompt="Napisz funkcję",
    files=["test.py"],
    model="cheap",
    wait=True,
    timeout=120,
)
print(result["status"])
print(result["output"])

# Async
import asyncio
result = asyncio.run(runner.run_async("aider", "Task"))
```

### `JobManager`

Zarządzanie jobami:

```python
from proxym.lib import JobManager

jobs = JobManager()

# Lista jobów
running = jobs.list(status="running")
done = jobs.list(status="done", limit=10)

# Pobierz job
job = jobs.get("job-id")

# Anuluj
jobs.cancel("job-id")

# Czekaj na zakończenie
result = jobs.wait("job-id", timeout=60)

# Eventy
events = jobs.events(limit=50)
```

## Przykłady

Zobacz `examples/library-usage/lib_examples.py` dla pełnych przykładów.

Uruchom przykłady:

```bash
cd /home/tom/github/wronai/proxy
python examples/library-usage/lib_examples.py
```

## Różnice vs CLI/HTTP API

| Funkcja | CLI (`proxym`) | Biblioteka (`proxym.lib`) |
|---------|---------------|---------------------------|
| Wymaga serwera | ✅ Tak | ❌ Nie |
| Wymaga HTTP | ✅ Tak | ❌ Nie |
| Baza SQLite | ✅ Tak | ✅ Tak (bezpośredni dostęp) |
| LLM | Przez proxy | Bezpośrednio (litellm) |
| Tool-e | Przez API | Bezpośrednio (executor) |
| Użycie w skryptach | Trudniejsze | Proste |
| Async/await | ❌ Nie | ✅ Tak |

## Wymagania

- Python 3.11+
- Zainstalowany `proxym` (`pip install -e .`)
- Skonfigurowane klucze API w `.env`

## Konfiguracja

Biblioteka używa tej samej konfiguracji co serwer (`.env`):

```bash
# .env
AI_PROXY_MASTER_KEY=sk-proxy-local-dev
OPENROUTER_API_KEY=sk-or-v1-...
ANTHROPIC_API_KEY=sk-ant-...
```

Konfiguracja jest ładowana automatycznie przez `get_settings()`.
