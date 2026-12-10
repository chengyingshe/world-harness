"""Public-interface-only town demo: six residents, work/shop/social loop."""
from __future__ import annotations
from dataclasses import dataclass
from world_harness import NPCHarness
from world_harness.activity import ActivityDef
from world_harness.economy import EconomyEngine
from world_harness.cognition.director import public_label

@dataclass(frozen=True)
class TownPack:
    residents: tuple[dict,...]
    map: dict
    values: dict
    economy_config: dict
    copy: dict
    def activities(self):
        return [ActivityDef('work'), ActivityDef('shop'), ActivityDef('social')]
    def economy(self): return EconomyEngine(self.economy_config)

def town_pack():
    people=tuple({'id':i,'name':name,'profession':job,'coins':20} for i,(name,job) in enumerate((('Aki','baker'),('Bo','carpenter'),('Cleo','teacher'),('Dae','farmer'),('Eli','tailor'),('Faye','grocer')),1))
    return TownPack(people, {'width':8,'height':8,'places':{'shop':[4,4],'square':[3,3]}}, {'decision_minutes':30,'shop_price':2}, {'items':{'bread':{}},'recipes':{}}, {'work':'works','shop':'shops','social':'meets'})

class VillagerHarness(NPCHarness):
    def activities(self): return self.pack.activities()
    def economy(self): return self.pack.economy()
    def needs_decay(self, agent, minutes):
        agent.setdefault('needs',{})['energy']=max(0,agent.get('needs',{}).get('energy',100)-minutes*.05)
    async def on_encounter(self, a, b, ctx):
        return [{'event_type':'social','actor_id':a.get('id'),'target_id':b.get('id'),'template_key':'social'}]
