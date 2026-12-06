"""Read-only HTTP snapshot sampler; select one game-clock hour, no auth needed."""
import argparse
import json
import time
from urllib.request import urlopen

p = argparse.ArgumentParser()
p.add_argument('snapshot_url')
p.add_argument('--hour', default='13')
p.add_argument('--seconds', type=int, default=1200)
p.add_argument('--step', type=int, default=5)
a = p.parse_args()
if a.step < 2 or a.seconds < a.step:
    p.error('step must be >=2 and duration must be at least one step')
seen = False
end = time.monotonic() + a.seconds
while time.monotonic() < end:
    with urlopen(a.snapshot_url, timeout=10) as response:
        sample = json.load(response)
    if sample['gameTime']['hhmm'][:2] == a.hour:
        seen = True
        animals = {aid: {k: own.get(k) for k in ('path', 'workshopArrival', 'crafting')}
                   for aid, own in sample['animals'].items() if str(aid).isdigit()}
        print(json.dumps(dict(gameTime=sample['gameTime'], serverTime=sample['serverTime'], animals=animals)), flush=True)
    elif seen:
        break
    time.sleep(a.step)
raise SystemExit(0 if seen else 1)
