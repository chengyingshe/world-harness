# Determinism and gates

## Discipline

- Derive time from `WorldClock`; do not depend on host call frequency.
- Use isolated `RngService.stream(domain, key)` or `roll`, with stable semantic keys. Separate movement, MCP, and domain randomness.
- Generate cognition outside fixed ticks and consume only a prepared read-only plan.
- Preserve the harness order: tick, movement/reconciliation, snapshot save, resource/event persistence, checkpoint, publication.
- Treat snapshots as host-owned state and respect adapter version tokens. Do not mutate them out of band.
- A tombstone must prevent a removed registry record from silently returning.

## Gate run

```bash
pytest -q
python tools/check-baseline.py --help
PYTHONPATH=src:. python -m examples.town > town-1.json
PYTHONPATH=src:. python -m examples.town > town-2.json
cmp town-1.json town-2.json
```

`tools/check-baseline.py` compares fixture/reference trajectories tick by tick and can run performance checks. Preserve stdout, stderr, exit code, and XML/JSON artifacts. Compare trajectory hashes or JSON at every relevant tick, not only the final state. Optional dependencies belong in host/docs environments, never core runtime dependencies.
