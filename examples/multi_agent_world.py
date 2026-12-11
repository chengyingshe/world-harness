"""Run a deterministic three-agent world without external services."""
import asyncio
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import hashlib
import json
from random import Random

from world_harness import AsyncioLock, MemoryEventBus, MemorySnapshotStore, TickContext, TickEngine, WorldGrid


def make_grid():
    world = {'width': 9, 'height': 9, 'version': 1, 'addressTiles': {'home:rest': [[2, 2]]},
             'layers': {'collision': [[False] * 9 for _ in range(9)],
                        'terrain': [['land'] * 9 for _ in range(9)]}}
    return WorldGrid(lambda: world, lambda _: 'home', lambda _: False,
                     address_aliases={}, default_sector='home')


async def run(ticks=6):
    grid, store, bus = make_grid(), MemorySnapshotStore(), MemoryEventBus()
    engine = TickEngine(AsyncioLock())
    initial = {str(i): grid.spawn_state({}, Random(i)) for i in range(1, 4)}
    for state in initial.values():
        state['pathStartedAt'] = 0
    await store.save(initial)
    trace = []

    async def step(ctx):
        now = ctx.data['tick'] * 1000
        for key, state in ctx.snapshot.items():
            arrived = grid.advance_movement(state, now)
            if arrived:
                y = 2 + int(key)
                x = 2 if state['tile'] == [5, y] else 5
                grid.start_path(state, [(x, y)], {}, now)
            event = {'type': 'position', 'agent': key, 'tick': ctx.data['tick'], 'pos': state['pos']}
            await bus.publish(event)

    async def tick(number):
        ctx = TickContext(snapshot=await store.get(), data={'tick': number})
        await engine.pipeline(ctx, (step,))
        await store.save(ctx.snapshot)
        trace.append(await store.get())
        assert trace[-1] == ctx.snapshot

    for number in range(ticks):
        await engine.run(1, lambda: tick(number))
    return hashlib.sha256(json.dumps([trace, bus.events], sort_keys=True).encode()).hexdigest()


async def main():
    first, second = await run(), await run()
    assert first == second
    print('Two identical trajectory hashes:', first)


if __name__ == '__main__':
    asyncio.run(main())
