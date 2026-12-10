# 30-minute quick start

Requirements: Python 3.12. From the repository root:

```bash
python -m venv .venv && . .venv/bin/activate
python -m pip install -e .
python -m examples.town
```

The command runs one deterministic day and prints six residents plus the event stream. A host uses `world_harness.host.create_app(harness)`; provide a `NPCHarness` subclass and a validated DomainPack with `map`, `activities`, `values`, `economy`, and `copy` sections.
