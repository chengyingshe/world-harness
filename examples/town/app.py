"""Deterministic town simulation using only public harness and economy APIs.

Known limitation (recorded in the stage-5 interface review): the demo has no
database, so ``Settlement`` phases that would persist rows in a real game are
no-ops and the event bus lock is an in-memory stand-in. Everything else --
DomainPack loading, ``VillagerHarness`` hooks, EconomyPlugin trade, Director
briefing and the FastAPI host template -- is the real public interface.
"""
from __future__ import annotations
import asyncio
import html
from .villagers import town_pack, VillagerHarness
from world_harness.cognition.director import Director
from world_harness.snapshot import MemorySnapshotStore
from world_harness.events import EventBus
from world_harness.rng import RngService
from world_harness.tick import TickEngine
from world_harness.harness import Settlement
from world_harness.host import HostConfig, create_app

class _MemoryLock:
    async def __aenter__(self): return self
    async def __aexit__(self, *args): return False

class _MemoryEvents:
    def lock(self, *args, **kwargs): return _MemoryLock()

def _build():
    """Assemble pack, economy and harness; return (harness, store, events)."""
    pack = town_pack(); economy = pack.economy()
    for person in pack.residents: economy.seed_balance(person['id'], person['coins'])
    economy.seed_balance('shop', 0)
    events = []; harness_ref = {}; state = {'day': 0}
    async def prepare(ctx):
        state['day'] += 1; ctx.data['day'] = state['day']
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
                     'destination': destination, 'coins': person['coins'],
                     'inventory': dict(person['inventory'])}
            ctx.events.append(event); events.append(event)
    async def noop(*args, **kwargs): return None
    store = MemorySnapshotStore()
    settlement = Settlement(lambda ctx: {}, noop, lambda snapshot: None, noop,
                            lambda: [], noop, noop, noop, lambda clock, rows: noop(rows),
                            lambda: None, 100)
    bus = _MemoryEvents()
    harness = VillagerHarness(pack, store, RngService(lambda domain, key: f'town:{domain}:{key}'),
                              EventBus(bus, 'town'), tick_engine=TickEngine(bus, 'town-lock'),
                              interval=1, prepare=prepare, decide=decide, settlement=settlement)
    harness_ref['harness'] = harness
    return harness, store, events, economy

async def _run(days: int = 1):
    harness, _store, events, economy = _build()
    for _ in range(days): await harness.tick()
    briefing = Director().briefing(events[-len(harness.pack.residents):], harness.pack.copy)
    return {'residents': len(harness.pack.residents), 'events': events, 'briefing': briefing,
            'balances': economy.balances_for()}

def create_town_app(decision_seconds: float = 60, movement_seconds: float = 5):
    """Build the town's public host entrypoint with its real snapshot store."""
    from fastapi.responses import HTMLResponse
    harness, store, events, _economy = _build()
    app = create_app(harness, config=HostConfig(decision_seconds=decision_seconds,
                                                movement_seconds=movement_seconds),
                     snapshot_store=store)
    app.state.town_events = events
    @app.get('/api/overview')
    async def town_overview():
        return {'map': harness.pack.map, 'events': list(events)}
    @app.get('/', response_class=HTMLResponse)
    async def town_page():
        places = ''.join(f"<li>{html.escape(name)} @ {pos}</li>"
                         for name, pos in harness.pack.map['places'].items())
        rows = ''.join(
            f"<li>day {e['day']} · {html.escape(e['resident'])} · {html.escape(e['activity'])}"
            f" · coins {e['coins']}</li>" for e in events[-30:])
        return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                '<meta http-equiv="refresh" content="5"><title>Town demo</title></head><body>'
                f"<h1>Town demo</h1><p>Map {harness.pack.map['width']}x{harness.pack.map['height']}</p>"
                f"<h2>Places</h2><ul>{places}</ul><h2>Events</h2><ul>{rows or '<li>none yet</li>'}</ul>"
                '</body></html>')
    return app

def simulate(days=1): return asyncio.run(_run(days))
if __name__ == '__main__':
    import json
    print(json.dumps(simulate(), ensure_ascii=False, sort_keys=True))
