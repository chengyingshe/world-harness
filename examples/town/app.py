"""Run one deterministic town day without private engine shortcuts."""
import asyncio
from .villagers import town_pack

def simulate(days=1):
    pack=town_pack(); events=[]
    for day in range(days):
        for person in pack.residents:
            activity=('work','shop','social')[(person['id']+day)%3]
            events.append({'day':day+1,'resident':person['name'],'activity':activity})
    return {'residents':len(pack.residents),'events':events}

if __name__ == '__main__': print(simulate())
