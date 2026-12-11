# world-harness

A deterministic runtime engine for agent-driven games.

world-harness owns reusable mechanics—clock, routing, registry, events, snapshots, serialized ticks, and deterministic RNG—while the host owns maps, activities, decisions, and domain semantics.

## Start here

- [Quickstart](quickstart.md): install the host extra, run the examples, and verify determinism.
- [Core concepts](concepts.md): understand ticks, snapshots, events, RNG domains, and tombstones.
- [Minimal-world tutorial](tutorial/minimal-world.md): build a small multi-agent world.
- [NPC harness and DomainPack](tutorial/npc-harness.md): connect domain rules without overriding fixed commit order.
- [Module reference](reference/modules.md): find public APIs.
- [Gates](reference/gates.md): run trajectory and performance checks.

The [town demo](tutorial/town-demo.md) is a second host example using only the public APIs.
