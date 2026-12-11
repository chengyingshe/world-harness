# Tutorial: a minimal multi-agent world

This tutorial uses the same public API as `examples/minimal_world.py`, then extends the idea to multiple agents.

## One deterministic agent

```python
import asyncio
from examples.minimal_world import run, trajectory_hash

async def main():
    snapshot, events = await run(5)
    print(snapshot, trajectory_hash(snapshot, events))

asyncio.run(main())
```

Run it with `PYTHONPATH=src:. python -m examples.minimal_world`. The example uses `WorldClock`, `RngService`, `MemorySnapshotStore`, `TickContext`, and `TickEngine.pipeline`.

## Add agents and events

A handler can initialize several records and append one event per movement:

```python
async def move_agents(ctx):
    for agent_id in ("alice", "bob"):
        agent = ctx.snapshot.setdefault(agent_id, {"x": 0, "y": 0})
        step = ctx.rng.stream("move", f"{agent_id}:{ctx.data['tick']}").choice([(1, 0), (-1, 0)])
        agent["x"] += step[0]
        agent["y"] += step[1]
        ctx.events.append({"type": "moved", "actor": agent_id})
```

Pass `(move_agents,)` to `TickEngine.pipeline`. Because each stream has an agent-specific key, adding Bob does not reorder Alice's random stream.

## Snapshot round-trip

After the pipeline, save `ctx.snapshot`. Load it through `MemorySnapshotStore.get()` in a new run and compare the JSON representation. For a production adapter, compare the adapter's version token as well; the host remains responsible for persistence semantics.
