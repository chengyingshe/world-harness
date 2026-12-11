# Module reference

| Module | Responsibility | Public entry points |
| --- | --- | --- |
| `clock` | Epoch-derived time | `WorldClock`, `game_time` |
| `grid` | Routing and movement | `WorldGrid`, `advance_movement`, `movement_position` |
| `registry` | Registration and tombstones | `initialize`, `track_new`, `resolve_gaps`, `resolve_pending`, `filter_candidates` |
| `events` | Event publication | `EventBus`, `persist_batch`, `publish_batch` |
| `snapshot` | Snapshot storage | `SnapshotStore`, `MemorySnapshotStore`, adapters |
| `tick` | Ordered serialized handlers | `TickContext`, `TickEngine.pipeline` |
| `rng` | Isolated deterministic randomness | `RngService.stream`, `RngService.roll` |
| `host` | Web assembly and DomainPack | `HostConfig`, `create_app`, `load_domain_pack` |
| `harness` | Fixed NPC lifecycle | `NPCHarness`, domain hooks |
| `economy` | Inventory, crafting, and trade | `EconomyEngine`, `EconomyPlugin` |

Minimal usage:

```python
from world_harness import RngService, TickContext, TickEngine
rng = RngService(lambda domain, key: f"{domain}:{key}")
```

The core package has no runtime dependencies. Install `.[host]` only when using FastAPI and Uvicorn.
