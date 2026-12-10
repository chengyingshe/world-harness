import json
from pathlib import Path
import pytest
from examples.town.app import simulate
from world_harness.host.domain import load_domain_pack, DomainPackError


def test_town_fixture_and_public_trade():
    result = simulate(1)
    assert result['residents'] == 6 and len(result['events']) == 6
    assert {e['activity'] for e in result['events']} == {'work', 'shop', 'social'}
    assert result['balances']['3'] == 18 and result['balances']['shop'] == 2
    assert all('destination' in e for e in result['events'])


def test_demo_reference_is_byte_stable():
    expected = json.loads(Path('examples/town/reference.json').read_text())
    assert simulate(1) == expected


def test_domain_pack_validation():
    pack = load_domain_pack(Path('examples/town/domain_pack.json'))
    assert len(pack.activities) == 3
    cases = [({'map': [], 'activities': ['x'], 'values': {}, 'economy': {'items': {}, 'recipes': {}}, 'copy': {}}, 'map'),
             ({'map': {'width': True, 'height': 1, 'places': {}}, 'activities': ['x'], 'values': {}, 'economy': {'items': {}, 'recipes': {}}, 'copy': {}}, 'map.width'),
             ({'map': {'width': 1, 'height': 1, 'places': []}, 'activities': ['x'], 'values': {}, 'economy': {'items': {}, 'recipes': {}}, 'copy': {}}, 'map.places'),
             ({'map': {'width': 1, 'height': 1, 'places': {}}, 'activities': ['x'], 'values': {'shop_price': -1}, 'economy': {'items': {}, 'recipes': {}}, 'copy': {}}, 'values.shop_price')]
    for invalid, path in cases:
        with pytest.raises(DomainPackError, match=path): load_domain_pack(invalid)


@pytest.mark.asyncio
async def test_public_economy_balance_and_host_adapters():
    from world_harness import EconomyEngine
    from world_harness.host import InMemorySnapshotStore, RedisSnapshotAdapter, PostgresSnapshotAdapter
    economy = EconomyEngine({'items': {}, 'recipes': {}})
    economy.seed_balance('shop', 2)
    assert economy.balance('shop') == 2 and economy.balances_for() == {'shop': 2}
    assert InMemorySnapshotStore()
    class FakeRedis:
        def __init__(self): self.values = {}
        async def get(self, key): return self.values.get(key)
        async def set(self, key, value): self.values[key] = value
    redis = FakeRedis(); redis_adapter = RedisSnapshotAdapter(redis)
    assert redis_adapter.store is not None
    pool = object()
    async def load(_pool): return {'version': 1}
    writes = []
    async def write(_conn, snapshot): writes.append(snapshot)
    pg = PostgresSnapshotAdapter(pool, load, write)
    assert await pg.get() == {'version': 1}




def test_town_host_exposes_map_and_events():
    import json, threading, time, urllib.request
    import uvicorn
    from examples.town.app import create_town_app
    app = create_town_app(decision_seconds=0.05, movement_seconds=0.05)
    server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=0, log_level='error'))
    thread = threading.Thread(target=server.run, daemon=True); thread.start()
    try:
        deadline = time.time() + 5
        while not server.started and time.time() < deadline: time.sleep(0.02)
        assert server.started
        port = server.servers[0].sockets[0].getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        with urllib.request.urlopen(base + '/', timeout=5) as r:
            page = r.read().decode()
        assert 'Town demo' in page and 'shop' in page
        payload = {}
        while time.time() < deadline:
            with urllib.request.urlopen(base + '/api/overview', timeout=5) as r:
                payload = json.load(r)
            if len(payload['events']) >= 6: break
            time.sleep(0.05)
        assert payload['map']['places']['shop'] == [4, 4]
        assert len(payload['events']) >= 6
        assert {e['activity'] for e in payload['events'][:6]} == {'work', 'shop', 'social'}
        with urllib.request.urlopen(base + '/healthz', timeout=5) as r:
            assert json.load(r) == {'ok': True, 'cognition': False}
        with urllib.request.urlopen(base + '/snapshot', timeout=5) as r:
            assert isinstance(json.load(r), dict)
        assert app.state.snapshot_store is not None
    finally:
        server.should_exit = True; thread.join(timeout=5)

def test_host_dual_clocks_snapshot_and_sse():
    import asyncio, json, threading, time, urllib.request
    import uvicorn
    from world_harness.host import HostConfig, InMemorySnapshotStore, create_app

    class FakeHarness:
        def __init__(self, store):
            self._snapshot_store = store; self.ticks = 0; self.moves = 0
        async def tick(self): self.ticks += 1
        async def advance_paths(self): self.moves += 1; return 1
        async def get_snapshot(self): return await self._snapshot_store.get()

    store = InMemorySnapshotStore()
    asyncio.run(store.save({'version': 7, 'animals': []}))
    harness = FakeHarness(InMemorySnapshotStore())
    app = create_app(harness, config=HostConfig(decision_seconds=0.05, movement_seconds=0.01),
                     snapshot_store=store)
    assert app.state.snapshot_store is store
    server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=0, log_level='error'))
    thread = threading.Thread(target=server.run, daemon=True); thread.start()
    try:
        deadline = time.time() + 5
        while not server.started and time.time() < deadline: time.sleep(0.02)
        assert server.started
        port = server.servers[0].sockets[0].getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        with urllib.request.urlopen(base + '/healthz', timeout=5) as r:
            assert json.load(r)['ok'] is True
        with urllib.request.urlopen(base + '/snapshot', timeout=5) as r:
            assert json.load(r) == {'version': 7, 'animals': []}
        with urllib.request.urlopen(base + '/events', timeout=5) as r:
            line = r.readline().decode()
            assert line.startswith('data:') and ('"tick"' in line or '"movement"' in line)
        time.sleep(0.2)
    finally:
        server.should_exit = True; thread.join(timeout=5)
    assert harness.ticks >= 2 and harness.moves > harness.ticks


def test_host_assembly_helpers_survive_package():
    # Existing hosts (doodle-zoo) import these from world_harness.host;
    # the host/ package must not shadow them away.
    import asyncio
    from world_harness.host import schedule_movement, start_decisions
    async def noop(): return None
    async def main():
        task = start_decisions(noop); await task
    asyncio.run(main())
    calls = []
    class FakeScheduler:
        def add_job(self, fn, trigger, **kw): calls.append((fn, trigger, kw)); return 'job'
    assert schedule_movement(FakeScheduler(), noop, seconds=20, job_id='move') == 'job'
    assert calls[0][1] == 'interval' and calls[0][2]['max_instances'] == 1
