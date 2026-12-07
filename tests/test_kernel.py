import asyncio
from contextlib import asynccontextmanager
from datetime import date
from random import Random
from types import SimpleNamespace

import pytest

from world_harness.clock import WorldClock
from world_harness.rng import RngService
from world_harness.snapshot import MemorySnapshotStore, RedisPostgresSnapshotStore
from world_harness.tick import AsyncioLock, TickContext, TickEngine, window_status


def test_seed_and_clock():
    rng = RngService(lambda domain, key: f'{key[0]}:{key[1]}')
    assert rng.stream('plan', ('2026-01-01', 42)).getstate() == Random('2026-01-01:42').getstate()
    clock = WorldClock(1767225600, date(2026, 1, 1), str)
    assert clock.time(1767225600 + 65)['hhmm'] == '00:13'
    assert clock.window_aligned(780, 840, 20)
    assert not clock.window_aligned(780, 840, 180)
    assert window_status(date(2026, 1, 1), 840, date(2026, 1, 1), 780, 840) == 'ended'


def test_opaque_snapshot_and_tombstones():
    async def run():
        store = MemorySnapshotStore()
        store.tombstones.add('2')
        await store.save({'1': {'ext': {'bag': [1]}}, '2': {}})
        result = await store.get()
        result['1']['ext']['bag'].append(2)
        assert await store.get() == {'1': {'ext': {'bag': [1]}}}
    asyncio.run(run())


@pytest.mark.parametrize('point', ['before_commit', 'after_commit', 'before_publish', 'after_publish', None])
def test_snapshot_write_order_atomicity_and_recovery(point):
    class Crash(Exception):
        pass

    async def run():
        db, cached, staged = {'v': 0}, {'v': 0}, None
        order = []

        @asynccontextmanager
        async def tx():
            nonlocal db
            yield
            if point == 'before_commit':
                raise Crash
            db = staged
            order.append('commit')
            if point == 'after_commit':
                raise Crash

        @asynccontextmanager
        async def acquire():
            yield SimpleNamespace(transaction=tx)

        async def write(conn, snapshot):
            nonlocal staged
            staged = snapshot.copy()
            order.append('write')

        async def load(pool):
            return db.copy()

        async def get(*, default=None):
            return cached if cached is not None else default

        async def invalidate():
            nonlocal cached
            order.append('invalidate')
            cached = None

        async def save(snapshot):
            nonlocal cached
            if point == 'before_publish':
                raise Crash
            assert db == snapshot
            cached = snapshot.copy()
            order.append('publish')
            if point == 'after_publish':
                raise Crash

        cache = SimpleNamespace(get=get, invalidate=invalidate, save=save)
        store = RedisPostgresSnapshotStore(SimpleNamespace(acquire=acquire), cache, load, write)
        if point:
            with pytest.raises(Crash):
                await store.save({'v': 1})
        else:
            await store.save({'v': 1})
        assert await store.get() == {'v': int(point != 'before_commit')}
        want = ['invalidate', 'write']
        if point != 'before_commit':
            want.append('commit')
        if point in (None, 'after_publish'):
            want.append('publish')
        assert order == want
    asyncio.run(run())


@pytest.mark.parametrize("legacy", [False, True])
def test_concurrent_tick_matches_serial_trace(legacy):
    async def run():
        async def execute_noop():
            pass

        calls = []
        def redis_lock(key, **options):
            calls.append((key, options))
            return lock
        engine = (TickEngine(redis=SimpleNamespace(lock=redis_lock), lock_key='world')
                  if legacy else TickEngine(lock=AsyncioLock()))
        results = []
        async def execute(value):
            async def prepare(ctx):
                results.append(('prepare', value))
                await asyncio.sleep(0)
            async def commit(ctx):
                results.append(('commit', value))
            await engine.run(180, lambda: engine.pipeline(TickContext(), (prepare, commit)))
        lock = asyncio.Lock()
        await asyncio.gather(*(execute(i) for i in range(10)))
        concurrent = results[:]
        results.clear()
        for i in range(10):
            await execute(i)
        assert concurrent == results
        if legacy:
            await engine.run(1, lambda: execute_noop())
            assert calls[:-1] == [('world', dict(timeout=360, blocking_timeout=20))] * 20
            assert calls[-1] == ('world', dict(timeout=20, blocking_timeout=20))
    asyncio.run(run())

def test_components_skip_only_unreachable_goal_sets():
    from world_harness.grid import WorldGrid
    width, height = 9, 9
    world = {'width': width, 'height': height, 'layers': {
        'collision': [[False] * width for _ in range(height)],
        'terrain': [['water' if x == 4 else 'soil' for x in range(width)] for _ in range(height)],
    }}
    grid = WorldGrid(lambda: world, lambda a: 'soil', bool,
                     address_aliases={}, default_sector='soil')
    assert grid.find_path((3, 4), [(5, 4)]) == []
    assert grid.find_path((3, 4), [(5, 4)], {'swims': True}) == [[4, 4], [5, 4]]
    assert grid.find_path((3, 4), [(5, 4), (2, 4)]) == [[2, 4]]
