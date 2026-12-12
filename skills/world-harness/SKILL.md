---
name: world-harness
description: Use when extending world-harness for an agent game world, deterministic simulation, NPC harness, DomainPack, tick/snapshot/replay, or MCP host integration. Do not use for generic game design, non-deterministic prototypes, or changes inside src/ without an explicit engine-maintainer task.
---

# world-harness development

Use this skill when a game needs the deterministic world runtime: tick ordering, snapshots, replay, NPC behavior, DomainPack content, or a HostAdapter/MCP boundary. It is not the right tool for generic game design, UI-only work, or a host that deliberately does not require deterministic replay.

Terminology: tick（时间步）, snapshot（快照）, registry（注册表）, tombstone（墓碑）, DomainPack（领域配置包）, NPCHarness（NPC harness）, HostAdapter（宿主适配器）.

## 1. Install and verify

From the repository root, install the package and host extras when needed:

```bash
python -m pip install git+https://github.com/chengyingshe/world-harness.git
python -m pip install -e '.[host]'
PYTHONPATH=src:. python examples/minimal_world.py
```

The minimal example runs five ticks twice and checks an identical trajectory hash. Run `pytest -q` and `python tools/check-baseline.py --help` before changing behavior. For a source checkout, keep `PYTHONPATH=src:.` on example commands.

## 2. Choose an integration path

| Need | Use | Result |
| --- | --- | --- |
| Reuse clock, grid, registry, events, snapshots, tick, or RNG | Core modules | A small host-owned integration |
| Add NPC policy and content while preserving commit order | `NPCHarness` + `DomainPack` | Domain hooks around fixed lifecycle operations |
| Serve a web host | `create_app` + `HostConfig` | Health, overview, snapshot, and SSE events |
| Expose an agent-facing protocol | `HostAdapter` + MCP server | Read tools by default; explicit queued writes |

Do not copy lifecycle logic into a host. Read the API references in `references/` before implementing an adapter.

## 3. Minimal five-step integration

1. Copy `examples/town/domain_pack.json` and define the five sections `map`, `activities`, `values`, `economy`, and `copy`.
2. Validate it with `load_domain_pack(path)`; fix the field path reported by `DomainPackError`.
3. Derive `NPCHarness` and implement only public domain hooks: activities, activity choice, destination, completion, need decay, encounters, economy, and persona creation.
4. Assemble the host with `create_app`/`HostConfig`, generate cognition outside ticks, run ticks, and inspect the snapshot/events.
5. Run tests, trajectory equivalence, performance gates, and the deterministic town regression.

The town demo is the canonical generic example; do not describe the engine as extracted from another project.

## 4. Red lines and invariants

- Never override `tick`, `_tick_locked`, `_commit_tick`, `advance_paths`, `reconcile_snapshot`, `get_snapshot`, or `save_snapshot`.
- Do not call cognition or an LLM inside a fixed tick. Generate a plan outside the tick and inject a read-only plan.
- Do not mutate a snapshot outside the serialized commit/movement boundary.
- Use `RngService.stream(domain, key)` or `RngService.roll`; keep semantic domain/key pairs stable and separate random domains.
- Preserve movement arrival, snapshot save, event publication, and commit order.
- Keep domain text and tuning in DomainPack; keep engine mechanics in the runtime.

## 5. Extension index

- Activities and policy: `references/domain-pack.md`, `references/hooks.md`
- Economy plugins: DomainPack `economy` plus the public `EconomyPlugin` API
- Cognition injection and event reactions: hooks and the out-of-tick plan boundary
- MCP read/write commands: `references/mcp.md`
- Determinism and gates: `references/determinism-and-gates.md`
- Operational failures: `references/troubleshooting.md`

## 6. Validation checklist

```bash
pytest -q
python tools/check-baseline.py --help
PYTHONPATH=src:. python -m examples.town > town-1.json
PYTHONPATH=src:. python -m examples.town > town-2.json
cmp town-1.json town-2.json
```

Also check trajectory equivalence against the fixture/reference, the performance threshold, the host example, and any new adapter tests. Keep stdout, stderr, exit code, and XML/JSON artifacts as acceptance evidence.

## 7. Documentation

- English site: https://chengyingshe.github.io/world-harness/
- Chinese site: https://chengyingshe.github.io/world-harness/zh/

The Chinese pages mirror the English pages; code and commands remain unchanged while explanatory text is translated.
