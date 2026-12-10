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

