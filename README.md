# world-harness

[English](README.md) | [简体中文](README.zh-CN.md)

A deterministic runtime engine for agent-driven games.

world-harness provides reusable world-runtime mechanisms for simulation games: a game clock, grid routing, an incremental registry, event publication, snapshot storage, serialized ticks, and deterministic random streams. The engine carries no game-specific semantics: hosts inject maps, terrain, phase labels, decision logic, and event reactions. Hosts implement agent decisions; the engine advances, persists, and verifies the world.

## Why it exists

The hard part of an agent-led game is not one agent's decision, but the world around it: time, movement, persistence, concurrent updates, and replayable determinism. world-harness implements those mechanics once so hosts can reuse them.

## Design principles

- **Zero runtime dependencies:** the core uses only the Python standard library; hosts inject Redis/Postgres-style clients through protocols.
- **Determinism:** identical inputs produce byte-for-byte equivalent trajectories; randomness is derived from host-provided seed strings.
- **Policy injection:** maps, terrain, phase labels, and event reactions remain in the host.
- **Verifiability:** trajectory-equivalence and performance gates make behavioral changes measurable.

## Architecture

![world-harness agent harness framework design](docs/assets/architecture.png)

The split is the design: `NPCHarness` fixes how the world advances (tick pipeline, commit order, snapshot/event protocols over deterministic mechanisms), while the host decides how agents think — through subclass hooks and a `DomainPack` of maps, numbers, and copy. Cognition (planner/reflector/director), the economy plugin, and the FastAPI/MCP host layer are optional and stay outside the fixed tick.

| Module | Responsibility |
| --- | --- |
| `clock` | Epoch-derived game time; hosts provide phase labels with `phase_for_hour`. |
| `grid` | Four-direction routing, arrival, movement interpolation, and host terrain policy. |
| `registry` | Incremental registration, unresolved gaps, pending records, and tombstones. |
| `events` | Event persistence and batch publication; host reactions stay outside the core. |
| `snapshot` | Snapshot stores and version-aware adapters. |
| `tick` | Serialized tick execution and ordered handler pipelines with `TickContext`. |
| `rng` | Deterministic `random.Random` streams and SHA-256 rolls. |
| `types` | Shared transport types such as `GameTime`, `Tile`, `Event`, and `Snapshot`. |
| `harness` | `NPCHarness`, which fixes tick, movement, snapshot, and commit ordering. |
| `economy` | `EconomyPlugin` for inventory, crafting, orders, and deterministic trading. |
| `host` | Optional FastAPI host template, DomainPack validation, SSE, and snapshot assembly. |
| `cognition` | Optional out-of-tick planner, reflector, director, and gateway layer. |

## Quick start

Requires Python 3.12 or newer.

```bash
pip install git+https://github.com/chengyingshe/world-harness.git
python -m pytest tests/
```

For the host template and examples:

```bash
python -m pip install -e '.[host]'
PYTHONPATH=src:. python examples/minimal_world.py
PYTHONPATH=src:. python -m examples.town
```

`examples/minimal_world.py` runs a deterministic five-tick world twice and checks that the trajectory hash matches. The town demo exercises `NPCHarness`, DomainPack loading, movement, events, and the economy plugin.

## Skill for extending world-harness

The repository includes a reusable development Skill for extending an agent game with deterministic ticks, snapshots, replay, NPCHarness, DomainPack, and MCP integration. Install it by copying `skills/world-harness` to `~/.claude/skills/` or to the project's `.claude/skills/` directory. Read the references under `skills/world-harness/references/` before implementing a host adapter.

## MCP and host integration

The optional host layer exposes `HostConfig` and `create_app`, with `/healthz`, `/snapshot`, and an SSE `/events` endpoint. Keep read-only world inspection separate from write operations: queue writes for the next tick boundary, validate them in the host, and let the serialized harness commit them. An MCP adapter can expose those same host capabilities without placing cognition inside a fixed tick.

## Documentation

The bilingual web tutorial is published at [world-harness documentation](https://chengyingshe.github.io/world-harness/). Start with the [English quickstart](https://chengyingshe.github.io/world-harness/en/quickstart/) or [中文快速开始](https://chengyingshe.github.io/world-harness/zh/quickstart/).

## Adopter and roadmap

**The first production adopter keeps its domain semantics in an adapter layer.** The 1.1 line includes the FastAPI host template, MCP stdio service, town demo, and integration documentation. Earlier milestones introduced `NPCHarness`, DomainPack, optional cognition, and the economy plugin.

## Local MCP integration

Run `python examples/multi_agent_world.py` to verify a stable multi-agent trajectory, or `python examples/mcp_example.py` for the in-memory host demonstration.

The stdio server is started with:

```bash
PYTHONPATH=examples python -m world_harness.mcp.server --adapter mcp_example:MemoryHost
```

The adapter points to a trusted local `HostAdapter` factory. By default it registers only read-only tools: `world.state`, `world.agents`, `world.agent`, `world.trajectory`, and `world.perf`. Pass `--allow-writes` only when needed; `world.command` queues work for a tick boundary and `world.tick` advances the serialized harness.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md), run the test suite and the baseline checks, and keep host policy separate from deterministic engine mechanics.

## License

MIT © Maxime SHE. See [LICENSE](LICENSE).
