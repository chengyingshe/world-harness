from pathlib import Path
from examples.town.app import simulate
from world_harness.host.domain import load_domain_pack, DomainPackError

def test_town_fixture():
    result=simulate(1)
    assert result['residents']==6 and len(result['events'])==6
    assert {e['activity'] for e in result['events']} == {'work','shop','social'}

def test_domain_pack_validation():
    pack=load_domain_pack(Path('examples/town/domain_pack.json'))
    assert len(pack.activities)==3
    try: load_domain_pack({'map':{}})
    except DomainPackError as exc: assert 'activities' in str(exc)
    else: assert False
