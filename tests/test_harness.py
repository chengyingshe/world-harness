import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from world_harness.activity import ActivityDef
from world_harness.harness import Movement, NPCHarness, Settlement
from world_harness.snapshot import MemorySnapshotStore
from world_harness.tick import TickEngine


def test_default_hooks_and_subclass_override():
    async def exercise():
        async def noop(ctx):
            pass

        class Demo(NPCHarness):
            def persona_factory(self, data: dict) -> dict:
                return {'voice': data['voice']}

        @asynccontextmanager
        async def lock(interval):
            yield

        deps = (SimpleNamespace(activities=lambda: [ActivityDef('idle')]),
                MemorySnapshotStore(), object(), object())
        options = dict(tick_engine=TickEngine(SimpleNamespace(lock=lambda *a, **kw: lock(0)), 'test'),
                       interval=1, prepare=noop, decide=noop, settlement=Settlement(
                           lambda ctx: ctx.snapshot, lambda ctx, snapshot: noop(ctx),
                           lambda snap: None, noop, list, noop, noop, noop,
                           lambda clock, events: noop(events), lambda: None, 1))
        base = NPCHarness(*deps, **options)
        child = Demo(*deps, **options)
        data = {'voice': 'formal', 'other': True}
        assert base.persona_factory(data) == data
        assert base.persona_factory(data) is not data
        assert child.persona_factory(data) == {'voice': 'formal'}
        assert [activity.key for activity in base.activities()] == ['idle']
        assert base.choose_activity({}, 'idle', {}) == 'idle'
        assert base.destination({}, 'idle', {}) is None
        assert await base.complete_activity({}, 'idle', {}) == []
        assert base.needs_decay({}, 1) is None
        assert await base.on_encounter({}, {}, {}) == []
        assert base.economy() is None

    asyncio.run(exercise())


def test_tick_and_route_order():
    async def exercise():
        log = []
        rng = object()

        @asynccontextmanager
        async def lock():
            log.append('lock')
            try:
                yield
            finally:
                log.append('unlock')

        def phase(label):
            async def run(ctx):
                assert ctx.rng is rng
                log.append(label)
            return run

        async def reconcile(snapshot):
            log.append('reconcile')

        async def agents(ids):
            return {i: {'id': i} for i in ids}

        async def arrive(aid, own, agent, snapshot, ctx):
            log.append('arrival')
            return 1

        async def finish(snapshot, ctx):
            log.append('finish')

        async def publish(ctx):
            assert not (await store.get())['1']['path']
            log.append('publish')

        def advance(own):
            own['path'] = []
            return True

        store = MemorySnapshotStore()
        await store.save({'1': {'path': [[1, 1]]}})
        async def social(ctx, snapshot):
            assert ctx.rng is rng
            ctx.events.extend(['expired', 'pending'])
            log.append('social')
            return ['previously persisted']

        async def resources(ctx):
            assert (await store.get())['1']['path']
            log.append('resources')

        async def event(event):
            log.append(event)

        async def checkpoint(snapshot):
            log.append('checkpoint')

        async def publish_rows(rows):
            log.extend(rows)

        async def persist(clock, events):
            assert events == ['pending']
            log.append('persist with retention')
            return events

        settlement = Settlement(lambda ctx: {'1': {'path': [[1, 1]]}}, social,
                                lambda snap: log.append('finalize'), resources,
                                lambda: ['first immediate', 'second immediate'], event,
                                checkpoint, publish_rows, persist,
                                lambda: log.append('after'), 1)
        h = NPCHarness(SimpleNamespace(activities=list), store, rng, None,
                       tick_engine=TickEngine(SimpleNamespace(lock=lambda *a, **kw: lock()), 'test'),
                       interval=1, prepare=phase('prepare'), decide=phase('decide'), settlement=settlement,
                       reconcile=reconcile,
                       movement=Movement(lock, agents, advance, dict, arrive, finish, publish),
                       before_save=lambda snapshot: log.append('save'))
        await h.tick()
        assert await h.advance_paths() == 1
        assert log == ['lock', 'prepare', 'decide', 'social', 'finalize', 'save', 'resources',
                       'first immediate', 'second immediate', 'checkpoint',
                       'previously persisted', 'persist with retention', 'pending', 'after', 'unlock',
                       'lock', 'reconcile', 'arrival', 'finish', 'save', 'publish', 'unlock']

    asyncio.run(exercise())


@pytest.mark.parametrize('operation', ['tick', '_tick_locked', '_commit_tick', 'advance_paths',
                                       'reconcile_snapshot', 'get_snapshot', 'save_snapshot'])
def test_fixed_operations_cannot_be_overridden(operation):
    with pytest.raises(TypeError, match=f'{operation} is a fixed NPCHarness operation'):
        type('Invalid', (NPCHarness,), {operation: lambda *args: None})
