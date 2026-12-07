"""Minimal agent-driven world on world-harness (dependency-free).

One agent wanders a grid for a few ticks. The world clock, the
deterministic RNG stream and the snapshot store all come from the
engine; the wandering rule is the host's own. Run it twice: the
printed trajectory hash is identical every time.

Usage: python examples/minimal_world.py
"""

import asyncio
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import hashlib
import json
from datetime import date

from world_harness import (
    MemorySnapshotStore,
    RngService,
    TickContext,
    TickEngine,
    WorldClock,
)

CLOCK = WorldClock(0, date(2026, 1, 1), lambda h: "day" if 6 <= h < 18 else "night", rate=12)
RNG = RngService(lambda domain, key: f"{domain}:{key}")
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


async def wander(ctx: TickContext) -> None:
    """Host decision body: one deterministic step per tick."""
    agent = ctx.snapshot.setdefault("agent-1", {"x": 0, "y": 0})
    dx, dy = ctx.rng.stream("move", str(ctx.data["tick"])).choice(DIRECTIONS)
    agent["x"] += dx
    agent["y"] += dy
    ctx.events.append({"type": "moved", "tick": ctx.data["tick"], "pos": [agent["x"], agent["y"]]})


async def run(ticks: int = 5) -> tuple[dict, list]:
    store = MemorySnapshotStore()
    events: list = []
    for tick in range(ticks):
        ctx = TickContext(
            snapshot=await store.get(),
            clock=CLOCK.time(),
            rng=RNG,
            data={"tick": tick},
        )
        await TickEngine.pipeline(ctx, (wander,))
        events.extend(ctx.events)
        await store.save(ctx.snapshot)
    return await store.get(), events


def trajectory_hash(snapshot: dict, events: list) -> str:
    payload = json.dumps({"snapshot": snapshot, "events": events}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


async def main() -> None:
    snapshot, events = await run()
    print("final snapshot:", json.dumps(snapshot, ensure_ascii=False))
    print("events:", len(events))
    print("trajectory hash:", trajectory_hash(snapshot, events))
    # Determinism check: a second run must produce the same trajectory.
    snapshot2, events2 = await run()
    assert trajectory_hash(snapshot2, events2) == trajectory_hash(snapshot, events)
    print("determinism check: OK (two runs, identical trajectory)")


if __name__ == "__main__":
    asyncio.run(main())
