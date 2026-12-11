# Core concepts

## Deterministic time and ticks

`WorldClock` derives game time from an epoch, date zero, rate, and `phase_for_hour`; it does not depend on how often a host calls a tick. `TickEngine.pipeline` runs handlers in the supplied order. A tick should consume a prepared, read-only plan rather than call an external cognition service.

## Snapshots and round trips

A snapshot is host-owned state passed through `TickContext`. `MemorySnapshotStore` is useful for tests and examples; production hosts can supply an adapter. Save the snapshot after applying the tick, then load it into a new context to verify a round trip.

## Events

Handlers append event dictionaries to `ctx.events`. The host decides how to persist and publish them. `EventBus` publishes JSON without embedding domain reactions in the engine.

## RNG domains

`RngService.stream(domain, key)` creates an isolated deterministic `random.Random`; `roll` provides a stable SHA-256 integer. Use semantic, stable domain/key values rather than global randomness.

## Registry tombstones

The registry tracks new IDs, unresolved gaps, pending inactive records, and deleted records. `filter_candidates` removes deleted metadata and deduplicates candidates; a tombstone prevents a removed record from silently returning.

## Commit invariants

`NPCHarness` fixes tick, movement, reconciliation, snapshot save, and publication order. Subclasses implement domain hooks; they must not override fixed operations.
