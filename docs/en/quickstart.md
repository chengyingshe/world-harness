# Quickstart

Commands below run from the repository root. Python 3.12+ is required.

## Install and run

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[host]'
PYTHONPATH=src:. python examples/minimal_world.py
PYTHONPATH=src:. python -m examples.town
```

The minimal example runs five ticks twice and asserts identical trajectory hashes. The town example prints deterministic JSON and exercises residents, events, and trading.

## Run the host template

```bash
PYTHONPATH=src:. python -m uvicorn examples.town.app:create_town_app --factory --port 8000
```

Open `http://127.0.0.1:8000/`. The host provides `/healthz`, `/api/overview`, `/snapshot`, and an SSE `/events` stream.

## Load a DomainPack

```python
from world_harness.host.domain import load_domain_pack

pack = load_domain_pack("examples/town/domain_pack.json")
print(pack.map, pack.activities)
```

A pack has `map`, `activities`, `values`, `economy`, and `copy` sections. Invalid input raises `DomainPackError` with a field path.

## Verify

```bash
pytest -q
python tools/check-baseline.py --help
PYTHONPATH=src:. python -m examples.town > town.json
```

Keep cognition outside fixed ticks, use stable RNG domain/key pairs, and preserve the harness commit order. See the [NPC tutorial](tutorial/npc-harness.md) for hooks and invariants.
