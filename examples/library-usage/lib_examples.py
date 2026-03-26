#!/usr/bin/env python3
"""
Przykłady użycia proxym jako biblioteki Python (bez serwera HTTP).

Ten skrypt pokazuje jak używać proxym bezpośrednio z kodu Python,
bez konieczności uruchamiania serwera HTTP.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Dodaj src do path jeśli uruchamiasz bez instalacji
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from proxym.lib import TicketManager, ToolRunner, LLMClient, JobManager


def example_tickets():
    """Przykład: Zarządzanie ticketami bezpośrednio."""
    print("=" * 60)
    print("📋 PRZYKŁAD 1: Zarządzanie ticketami")
    print("=" * 60)
    
    # Inicjalizacja managera (bez serwera!)
    tickets = TicketManager()
    
    # Utwórz ticket
    ticket = tickets.create(
        task="Naprawić bug w logowaniu użytkowników",
        type_="bug",
        priority="high",
        files=["auth.py", "login.html"],
    )
    print(f"✅ Utworzono ticket: {ticket.id}")
    print(f"   Tytuł: {ticket.task[:50]}...")
    print(f"   Status: {ticket.status.value}")
    print(f"   Priorytet: {ticket.priority.value}")
    
    # Dodaj komentarz
    tickets.comment(ticket.id, "developer", "Znalazłem przyczynę - brak walidacji")
    print(f"✅ Dodano komentarz")
    
    # Zmień status
    tickets.update(ticket.id, status="in_progress")
    print(f"✅ Zmieniono status na 'in_progress'")
    
    # Przypisz tool
    tickets.assign_tool(ticket.id, "aider", model="cheap")
    print(f"✅ Przypisano tool 'aider' z modelem 'cheap'")
    
    # Lista wszystkich ticketów
    all_tickets = tickets.list()
    print(f"\n📊 Wszystkich ticketów: {len(all_tickets)}")
    
    # Pobierz zaktualizowany ticket
    updated = tickets.get(ticket.id)
    print(f"\n📄 Aktualny status: {updated.status.value}")
    print(f"   Komentarze: {len(updated.comments)}")
    for c in updated.comments:
        print(f"     - {c.author}: {c.content[:50]}...")
    
    return ticket.id


def example_llm():
    """Przykład: Użycie LLM bezpośrednio."""
    print("\n" + "=" * 60)
    print("🤖 PRZYKŁAD 2: LLM bezpośrednio (bez serwera)")
    print("=" * 60)
    
    # Inicjalizacja klienta LLM
    llm = LLMClient(model="cheap")  # lub "balanced", "premium", "local"
    
    # Prosty chat
    print("\n💬 Pytanie: 'Napisz funkcję hello() w Pythonie'")
    response = llm.chat(
        "Napisz funkcję hello() w Pythonie",
        system="Jesteś pomocnym programistą Python",
    )
    print(f"📝 Odpowiedź ({response.model}):")
    print(response.content[:500])
    print(f"\n📊 Tokeny: {response.input_tokens} input + {response.output_tokens} output")
    
    # Konwersacja z historią
    print("\n💬 Konwersacja z kontekstem:")
    messages = [
        {"role": "system", "content": "Jesteś ekspertem od SQL"},
        {"role": "user", "content": "Jak zoptymalizować zapytanie z JOIN?"},
    ]
    response = llm.complete(messages)
    print(f"📝 Odpowiedź ({response.model}):")
    print(response.content[:300])
    
    # Streaming
    print("\n💬 Streaming (fragmenty w czasie rzeczywistym):")
    print("   ", end="", flush=True)
    for chunk in llm.stream("Napisz 'Hello World' 3 razy"):
        print(chunk, end="", flush=True)
    print()


def example_tools_sync(ticket_id: str | None = None):
    """Przykład: Uruchamianie toolów synchronicznie."""
    print("\n" + "=" * 60)
    print("🛠️  PRZYKŁAD 3: Uruchamianie tooli (synchronicznie)")
    print("=" * 60)
    
    runner = ToolRunner()
    
    # Lista dostępnych tooli
    print("\n📋 Dostępne tool-e:")
    tools = runner.list_tools()
    for tool in tools[:5]:  # Pokaż pierwsze 5
        status = "✅" if tool["available"] else "❌"
        print(f"   {status} {tool['name']}: {tool['description'][:40]}...")
    
    # Przykład uruchomienia (zakomentowany - wymaga skonfigurowanego toola)
    # print("\n🚀 Uruchamianie aider...")
    # result = runner.run(
    #     tool="aider",
    #     prompt="Napisz testy dla funkcji calculate()",
    #     files=["calculator.py"],
    #     model="cheap",
    #     wait=True,
    #     timeout=120,
    # )
    # print(f"Status: {result['status']}")
    # print(f"Output: {result['output'][:300]}")
    # if result['error']:
    #     print(f"Błąd: {result['error']}")


def example_jobs():
    """Przykład: Zarządzanie jobami."""
    print("\n" + "=" * 60)
    print("⚙️  PRZYKŁAD 4: Zarządzanie jobami")
    print("=" * 60)
    
    jobs = JobManager()
    
    # Lista jobów
    print("\n📊 Aktywne joby:")
    active = jobs.list(status="running")
    if active:
        for job in active[:3]:
            print(f"   🏃 {job['id'][:8]}... {job['tool']} - {job['status']}")
    else:
        print("   (brak aktywnych jobów)")
    
    # Ostatnie zakończone
    print("\n📊 Ostatnie zakończone:")
    done = jobs.list(status="done", limit=3)
    for job in done:
        print(f"   ✅ {job['id'][:8]}... {job['tool']} - {job.get('output', '')[:50]}...")
    
    # Eventy
    print("\n📊 Ostatnie eventy:")
    events = jobs.events(limit=5)
    for event in events:
        print(f"   📡 {event['type']} - {event['aggregate_id'][:8]}...")


def example_full_workflow():
    """Przykład: Pełny workflow - ticket → tool → job."""
    print("\n" + "=" * 60)
    print("🔄 PRZYKŁAD 5: Pełny workflow")
    print("=" * 60)
    
    tickets = TicketManager()
    runner = ToolRunner()
    jobs = JobManager()
    
    # 1. Utwórz ticket
    print("\n1️⃣ Tworzenie ticketu...")
    ticket = tickets.create(
        task="Zrefaktoryzować moduł auth",
        type_="feature",
        priority="medium",
        files=["auth.py", "models.py"],
    )
    print(f"   ✅ {ticket.id}")
    
    # 2. Przypisz tool
    print("\n2️⃣ Przypisanie toola...")
    tickets.assign_tool(ticket.id, "aider", model="cheap")
    print(f"   ✅ Przypisano aider")
    
    # 3. Aktualizuj status
    print("\n3️⃣ Aktualizacja statusu...")
    tickets.update(ticket.id, status="in_progress")
    print(f"   ✅ Status: in_progress")
    
    # 4. Dodaj komentarz z LLM (opcjonalnie)
    print("\n4️⃣ Analiza LLM (opcjonalna)...")
    llm = LLMClient(model="cheap")
    analysis = llm.chat(
        f"Jak zrefaktoryzować moduł autoryzacji? Pliki: auth.py, models.py",
        system="Jesteś ekspertem od refaktoryzacji",
    )
    tickets.comment(ticket.id, "llm-analysis", analysis.content[:200])
    print(f"   ✅ Dodano analizę LLM")
    
    print("\n" + "=" * 60)
    print("✅ Workflow zakończony!")
    print(f"   Ticket: {ticket.id}")
    print(f"   Tool: aider (model: cheap)")
    print(f"   Status: in_progress")
    print("=" * 60)


def main():
    """Główna funkcja z przykładami."""
    print("\n" + "🚀 PROXYM LIB - Przykłady użycia jako biblioteki" + "\n")
    print("   Użycie proxym bezpośrednio z Pythona (bez serwera HTTP)")
    
    try:
        # Przykład 1: Tickets
        ticket_id = example_tickets()
        
        # Przykład 2: LLM
        example_llm()
        
        # Przykład 3: Tools
        example_tools_sync(ticket_id)
        
        # Przykład 4: Jobs
        example_jobs()
        
        # Przykład 5: Full workflow
        example_full_workflow()
        
    except Exception as e:
        print(f"\n❌ Błąd: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("\n" + "=" * 60)
    print("🎉 Wszystkie przykłady zakończone!")
    print("=" * 60)
    print("\nMożesz teraz używać proxym bezpośrednio w swoich skryptach:")
    print("   from proxym.lib import TicketManager, ToolRunner, LLMClient")
    print("   tickets = TicketManager()")
    print("   ticket = tickets.create('Task', type_='task')")
    print()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
