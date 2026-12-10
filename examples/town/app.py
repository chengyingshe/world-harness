"""Deterministic town simulation using the public harness and economy APIs."""
from __future__ import annotations
import asyncio
from .villagers import town_pack, VillagerHarness
from world_harness.cognition.director import Director


def _engine(pack):
    engine = pack.economy()
    engine.balances.update({(str(person['id']), 'coins'): person['coins'] for person in pack.residents})
    return engine


async def _run(days: int = 1):
    pack = town_pack()
    economy = _engine(pack)
    events = []
    async def prepare(ctx):
        ctx.data['day'] = ctx.data.get('day', 0) + 1

    async def decide(ctx):
        for person in pack.residents:
            energy = person.get('energy', 100)
            activity = ('work' if person['profession'] in {'baker', 'farmer', 'tailor'}
                        else 'shop' if person['profession'] == 'teacher' else 'social')
            person['energy'] = max(0, energy - 10)
            if activity == 'shop':
                order = economy.create_order('shop', 'bread', 1, pack.values['shop_price'])
                economy.balances.setdefault(('shop', 'coins'), 0)
                economy.fill_order(order.order_id, str(person['id']), day=ctx.data['day'])
                person['coins'] = economy.balances[(str(person['id']), 'coins')]
                person.setdefault('inventory', {})['bread'] = person.get('inventory', {}).get('bread', 0) + 1
            event = {'day': ctx.data['day'], 'resident': person['name'], 'activity': activity,
                     'coins': person['coins'], 'inventory': dict(person.get('inventory', {}))}
            ctx.events.append(event)
            events.append(event)

    from world_harness.snapshot import MemorySnapshotStore
    from world_harness.events import EventBus
    from world_harness.rng import RngService
    from world_harness.tick import TickEngine
    from world_harness.harness import Settlement
    class Lock:
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False
    class Redis:
        def lock(self, *args, **kwargs): return Lock()
    async def noop(*args, **kwargs): return None
    store = MemorySnapshotStore()
    settlement = Settlement(lambda ctx: {}, noop, lambda snapshot: None, noop, lambda: [], noop,
                            noop, noop, noop, lambda: None, 100)
    harness = VillagerHarness(pack, store, RngService(lambda domain, key: f'town:{domain}:{key}'), EventBus(Redis(), 'town'),
                              tick_engine=TickEngine(Redis(), 'town-lock'), interval=1,
                              prepare=prepare, decide=decide, settlement=settlement)
    for _ in range(days):
        await harness.tick()
    briefing = Director().briefing(events[-len(pack.residents):], pack.copy)
    balances = {key[0]: value for key, value in economy.balances.items()}
    return {'residents': len(pack.residents), 'events': events, 'briefing': briefing, 'balances': balances}


def simulate(days=1):
    return asyncio.run(_run(days))


if __name__ == '__main__':
    print(simulate())
