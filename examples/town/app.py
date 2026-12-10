"""Deterministic town simulation using only public harness and economy APIs."""
from __future__ import annotations
import asyncio
from .villagers import town_pack, VillagerHarness
from world_harness.cognition.director import Director
from world_harness.snapshot import MemorySnapshotStore
from world_harness.events import EventBus
from world_harness.rng import RngService
from world_harness.tick import TickEngine
from world_harness.harness import Settlement

class _MemoryLock:
    async def __aenter__(self): return self
    async def __aexit__(self, *args): return False

class _MemoryEvents:
    def lock(self, *args, **kwargs): return _MemoryLock()

async def _run(days: int = 1):
    pack = town_pack(); economy = pack.economy()
    for person in pack.residents: economy.seed_balance(person['id'], person['coins'])
    economy.seed_balance('shop', 0)
    events = []; harness_ref = {}
    async def prepare(ctx): ctx.data['day'] = ctx.data.get('day', 0) + 1
    async def decide(ctx):
        harness = harness_ref['harness']
        for person in pack.residents:
            activity = harness.choose_activity(person, None, {})
            destination = harness.destination(person, activity, {})
            if activity == 'shop':
                order = economy.create_order('shop', 'bread', 1, pack.values['shop_price'])
                economy.fill_order(order.order_id, person['id'], day=ctx.data['day'])
                person['inventory']['bread'] = person['inventory'].get('bread', 0) + 1
            await harness.complete_activity(person, activity, ctx)
            harness.needs_decay(person, 200)
            person['coins'] = economy.balance(person['id'])
            event = {'day': ctx.data['day'], 'resident': person['name'], 'activity': activity,
                     'destination': destination, 'coins': person['coins'], 'inventory': dict(person['inventory'])}
            ctx.events.append(event); events.append(event)
    async def noop(*args, **kwargs): return None
    store = MemorySnapshotStore(); settlement = Settlement(lambda ctx: {}, noop, lambda snapshot: None, noop,
        lambda: [], noop, noop, noop, lambda clock, rows: noop(rows), lambda: None, 100)
    bus = _MemoryEvents()
    harness = VillagerHarness(pack, store, RngService(lambda domain, key: f'town:{domain}:{key}'), EventBus(bus, 'town'),
        tick_engine=TickEngine(bus, 'town-lock'), interval=1, prepare=prepare, decide=decide, settlement=settlement)
    harness_ref['harness'] = harness
    for _ in range(days): await harness.tick()
    briefing = Director().briefing(events[-len(pack.residents):], pack.copy)
    return {'residents': len(pack.residents), 'events': events, 'briefing': briefing,
            'balances': economy.balances_for()}

def simulate(days=1): return asyncio.run(_run(days))
if __name__ == '__main__':
    import json
    print(json.dumps(simulate(), ensure_ascii=False, sort_keys=True))
