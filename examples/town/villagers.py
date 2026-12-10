"""Public-interface-only town demo: residents, hooks, movement, and trade."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

from world_harness import NPCHarness
from world_harness.activity import ActivityDef
from world_harness.economy import EconomyEngine
from world_harness.host.domain import load_domain_pack

_PACK_PATH = Path(__file__).with_name('domain_pack.json')

@dataclass(frozen=True)
class TownPack:
    residents: tuple[dict, ...]
    map: dict
    values: dict
    economy_config: dict
    copy: dict
    activities_config: list
    def activities(self):
        return [ActivityDef(item['key'] if isinstance(item, dict) else item) for item in self.activities_config]
    def economy(self): return EconomyEngine(self.economy_config)

def town_pack():
    config = load_domain_pack(_PACK_PATH)
    people = tuple({'id': i, 'name': name, 'profession': job, 'coins': 20,
                    'needs': {'energy': 100}, 'inventory': {}}
                   for i, (name, job) in enumerate((('Aki','baker'),('Bo','carpenter'),('Cleo','teacher'),
                                                     ('Dae','farmer'),('Eli','tailor'),('Faye','grocer')), 1))
    return TownPack(people, config.map, config.values, config.economy, config.copy, config.activities)

class VillagerHarness(NPCHarness):
    def activities(self): return self.pack.activities()
    def economy(self): return self.pack.economy()
    def choose_activity(self, agent, plan, world):
        if isinstance(plan, str): return plan
        return {'baker':'work','farmer':'work','tailor':'work','teacher':'shop'}.get(agent['profession'], 'social')
    def destination(self, agent, activity, world):
        return self.pack.map['places'].get('shop' if activity == 'shop' else 'square')
    async def complete_activity(self, agent, activity, ctx):
        if activity == 'shop': return [{'event_type': 'purchase', 'actor_id': agent['id']}]
        return []
    def needs_decay(self, agent, minutes):
        agent['needs']['energy'] = max(0, agent['needs']['energy'] - minutes * .05)
    async def on_encounter(self, a, b, ctx):
        return [{'event_type':'social','actor_id':a.get('id'),'target_id':b.get('id'),'template_key':'social'}]
