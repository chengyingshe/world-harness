"""Deterministic runtime engine for agent-driven games.

Hosts inject all policy (map, terrain, phase labels, decision bodies);
the engine owns clock, routing, registry, events, snapshots and
serialized ticks. Zero dependencies, standard library only.
"""

from .clock import WorldClock
from .events import EventBus, EventSink, MemoryEventBus, RedisEventBus, validate_event
from .grid import WorldGrid
from .registry import (
    Registry,
    filter_candidates,
    initialize,
    resolve_gaps,
    resolve_pending,
    track_new,
)
from .rng import RngService
from .snapshot import (
    MemorySnapshotStore,
    RedisPostgresSnapshotStore,
    RedisSnapshotStore,
    SnapshotStore,
)
from .tick import AsyncioLock, Lock, RedisLock, TickContext, TickEngine
from .types import Event, GameTime, Snapshot, Tile

__all__ = [
    "WorldClock",
    "WorldGrid",
    "RngService",
    "Registry",
    "TickEngine",
    "TickContext",
    "Lock",
    "AsyncioLock",
    "RedisLock",
    "EventBus",
    "EventSink",
    "RedisEventBus",
    "MemoryEventBus",
    "validate_event",
    "RedisSnapshotStore",
    "MemorySnapshotStore",
    "RedisPostgresSnapshotStore",
    "SnapshotStore",
    "GameTime",
    "Tile",
    "Event",
    "Snapshot",
    "initialize",
    "track_new",
    "resolve_gaps",
    "resolve_pending",
    "filter_candidates",
]
