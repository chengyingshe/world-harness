# Tutorial: NPCHarness and DomainPack

`NPCHarness` owns serialized tick and movement order. A host supplies storage, RNG, event, and settlement callbacks; a subclass supplies domain hooks.

## DomainPack

```python
from world_harness.host.domain import load_domain_pack
pack = load_domain_pack("examples/town/domain_pack.json")
```

The five required sections are `map`, `activities`, `values`, `economy`, and `copy`. Keep numeric configuration and domain text in the pack, not in fixed engine operations.

## Hooks

| Hook | Purpose |
| --- | --- |
| `activities` | Return `ActivityDef` definitions. |
| `choose_activity` | Select an activity from a plan and world. |
| `destination` | Resolve a route destination. |
| `complete_activity` | Produce completion events and effects. |
| `needs_decay` | Apply host-specific need decay. |
| `on_encounter` | Produce social encounter events. |
| `economy` | Return an `EconomyPlugin` or `None`. |
| `persona_factory` | Construct a host persona copy. |

Do not override `tick`, `_tick_locked`, `_commit_tick`, `advance_paths`, `reconcile_snapshot`, `get_snapshot`, or `save_snapshot`. Cognition is generated outside ticks and only read inside them.
