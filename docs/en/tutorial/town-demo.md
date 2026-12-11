# Tutorial: town demo

The town demo in `examples/town/` is a small host integration. `town_pack()` loads `domain_pack.json`, creates six generic residents, and returns an immutable `TownPack` configuration. `VillagerHarness` implements activities, destinations, completion events, energy decay, encounters, and an economy through public hooks.

Run it with:

```bash
PYTHONPATH=src:. python -m examples.town
```

The output is JSON containing residents, events, and a briefing. The same code and seed produce the same result. To serve the host page:

```bash
PYTHONPATH=src:. python -m uvicorn examples.town.app:create_town_app --factory --port 8000
```

Read `examples/town/villagers.py` alongside this page: it demonstrates how domain policy stays in the adapter while the harness keeps ordering and persistence rules fixed.
