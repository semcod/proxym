# Comprehensive NLP Test Report

**Date:** Wed Mar 25 15:39:27 CET 2026
**Duration:** ~106 seconds

## Summary

| Metric | Count |
|--------|-------|
| **Total Tests** | 53 |
| **Passed** | 53 |
| **Failed** | 0 |
| **DSL Matches** | 48 |
| **LLM Errors** | 4 |
| **Pass Rate** | 100.0% |

## Coverage

### Queries Tested
- status, vms, tickets, board, sprints, projects
- models, providers, logs, costs, diagnose
- tools, jobs, queue

### Commands Tested
- Tickets: create (all variants), dispatch, assign, close, analyze
- Sprints: create, start, close, add ticket
- Projects: register, remove
- VMs: create, start, stop, restart, delete, snapshot, restore, switch
- Batch: dispatch all, run workflow

### Languages
- English (all commands)
- Polish (selected commands)

## Performance

### Slow Commands (>500ms)
- status query: 745ms
- vms list: 1722ms
- tickets list: 613ms
- board view: 659ms
- sprints list: 639ms
- projects list: 1457ms
- models list: 739ms
- providers list: 623ms
- logs view: 622ms
- costs view: 1117ms
- diagnose: 1092ms
- tools list: 801ms
- jobs list: 770ms
- queue view: 1875ms
- create simple ticket: 551ms
- create priority ticket: 606ms
- create ticket in project: 557ms
- dispatch ticket: 550ms
- analyze ticket: 1552ms
- utwórz ticket: 618ms
- utwórz w projekcie: 574ms
- create sprint: 545ms
- start sprint: 559ms
- close sprint: 571ms
- add ticket to sprint: 538ms
- utwórz sprint: 589ms
- add project with tool: 600ms
- remove project: 511ms
- zarejestruj projekt: 515ms
- start VM: 755ms
- stop VM: 644ms
- restart VM: 566ms
- delete VM: 562ms
- snapshot VM: 532ms
- restore VM: 610ms
- switch project: 552ms
- stwórz VM: 596ms
- dispatch all tickets: 613ms
- run task: 1115ms
- only spaces: 635ms
- special chars: 540ms
- very long task: 1558ms
- multiple spaces: 605ms

## Failures

**No failures!** ✅

## DSL Schema Coverage

- **Version:** 2.0
- **Queries:** 0
N/A
- **Commands:** 0
N/A

## Recommendations

✅ All tests passing! NLP commands are fully functional.
