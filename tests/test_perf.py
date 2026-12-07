import asyncio
from statistics import median
from time import perf_counter

from world_harness import AsyncioLock, MemorySnapshotStore, TickContext, TickEngine


def test_small_in_memory_tick_smoke():
    async def run():
        store, engine = MemorySnapshotStore(), TickEngine(AsyncioLock())
        await store.save({'a': {'count': 0}})

        async def step(ctx):
            ctx.snapshot['a']['count'] += 1

        async def tick():
            ctx = TickContext(snapshot=await store.get())
            await engine.pipeline(ctx, (step,))
            await store.save(ctx.snapshot)

        timings = []
        for _ in range(1000):
            start = perf_counter()
            await engine.run(1, tick)
            timings.append(perf_counter() - start)
        assert await store.get() == {'a': {'count': 1000}}
        assert median(timings) < .05  # Smoke check, not a host performance gate.
    asyncio.run(run())
