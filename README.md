# world-harness

Agent 驱动游戏的确定性世界运行时引擎。

world-harness 为模拟类游戏提供世界运行时的通用机制：游戏时钟、网格寻路、注册表、事件发布、快照存储、序列化 tick 与确定性随机流。引擎本身不携带任何具体游戏的语义——地图、地形、阶段标签、决策逻辑、事件反应全部由宿主注入。宿主只需要实现自己的 agent 决策，世界如何推进、如何保存、如何保证确定性，都由引擎负责。

> **English summary** — world-harness is a deterministic runtime engine for agent-driven games: epoch-derived game clock, grid routing, an incremental registry, event publication, snapshot storage, serialized ticks, and deterministic RNG streams. It carries no game-specific semantics: hosts inject all policy (map, terrain, phase labels, decision bodies, event reactions). Zero dependencies, standard library only.

## 为什么需要它

写一个 agent 自主生活的游戏世界时，真正难的不是单个 agent 的决策，而是世界本身：时间怎么走、agent 怎么移动、状态怎么保存、两个人同时改世界怎么办、回放如何保证两次运行完全一致。这些机制与游戏题材无关，应该只实现一次、到处复用。world-harness 就是这一次实现。

设计原则：

- **零依赖**：仅 Python 标准库；Redis / Postgres 等外部客户端由宿主以鸭子类型注入。
- **确定性**：相同输入产生逐字节相同的轨迹；所有随机性经宿主种子字符串派生。
- **策略注入**：地图、地形、阶段标签、事件反应等全部留在宿主，内核只保留机制。
- **可验证**：同一套轨迹等价与性能门禁适用于任何宿主，改动是否改变世界行为可以算出来，而不是凭感觉。

## 架构

| 模块 | 职责 |
| --- | --- |
| `clock` | 纪元派生的游戏时间算式：时间推进与 tick 节奏无关；阶段标签由宿主经 `phase_for_hour` 注入 |
| `grid` | 网格寻路与到达判定：精确 L1 启发式、连通性预检、地形可走性由宿主策略决定 |
| `registry` | 增量注册表：未决缺口追踪与墓碑（tombstone）转换 |
| `events` | 事件落库与批量发布，不含宿主侧反应逻辑 |
| `snapshot` | 快照传输与缓存状态同步，记录内容对内核不透明 |
| `tick` | 序列化 tick：`TickEngine` 持锁执行宿主提供的 tick 体，`pipeline` 按序运行 handler 链；`TickContext` 携带 snapshot / clock / events / rng |
| `rng` | 确定性随机流与哈希掷骰：`RngService` 只做 `random.Random(seed)` 与 sha256 掷骰，种子字符串格式由宿主提供 |
| `types` | 共享传输类型（`GameTime`、`Tile`、`Event`、`Snapshot`），应用字段不透明 |
| `harness` | `NPCHarness` 基类：固定 tick/移动/快照提交顺序，子类只实现领域钩子 |
| `economy` | EconomyPlugin：库存、制作站队列、交易接口（挂单/成交/AMM 价格池、双币账本） |
| `host` | FastAPI 宿主模板：决策+移动双时钟、快照装配、SSE、健康检查、DomainPack 五段校验（`world_harness[host]`） |
| `cognition`（可选层） | LLM 网关、Planner / Reflector / Director 与 AgentScope 适配器：认知在 tick 外生成、tick 内只读，预算/审计/限流与模板回退由机制层提供，提示与文案由宿主注入；核心包不依赖它（`pip install world-harness[cognition]`） |

## 快速开始

要求 Python ≥ 3.12。

```bash
pip install git+https://github.com/chengyingshe/world-harness.git
python -m pytest tests/   # 内核等价性测试
```

最小示例（完整可运行版见 `examples/minimal_world.py`）：

```python
import asyncio
from datetime import date
from world_harness import WorldClock, RngService, MemorySnapshotStore, TickContext, TickEngine

clock = WorldClock(0, date(2026, 1, 1), lambda h: "day" if 6 <= h < 18 else "night", rate=12)
rng = RngService(lambda domain, key: f"{domain}:{key}")
store = MemorySnapshotStore()

async def wander(ctx: TickContext) -> None:
    agent = ctx.snapshot.setdefault("agent-1", {"x": 0, "y": 0})
    dx, dy = rng.stream("move", str(ctx.data["tick"])).choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
    agent["x"] += dx
    agent["y"] += dy

async def main() -> None:
    for tick in range(5):
        ctx = TickContext(snapshot=await store.get(), clock=clock.time(), rng=rng, data={"tick": tick})
        await TickEngine.pipeline(ctx, (wander,))
        await store.save(ctx.snapshot)
    print(await store.get())

asyncio.run(main())
```

同一个种子、同一组输入，跑多少次都是同一条轨迹——这是引擎对宿主的核心承诺。

## 采用者

- **doodle-zoo**（涂鸦动物园，https://zoo.maxime-she.site）：第一个生产采用者。动物园的动物自主生活世界运行在本引擎之上，动物语义（物种、行为、地图策略）全部留在 zoo 侧的适配层。

## 路线图

- 0.2：`NPCHarness` 基类与 DomainPack（钩子方法 + 默认实现）。
- 0.3：可选认知层（Planner / Reflector / Director，tick 外生成、tick 内只读）。
- 0.4：EconomyPlugin（制作、库存、交易接口）。
- 1.0（当前）：FastAPI 宿主模板 + 小镇居民 demo 第二实例验证 + 接入文档与 skill；新游戏按 `docs/quickstart.md` 与 `skills/world-harness/SKILL.md` 一天内可开工。

## 许可

MIT © Maxime SHE。见 [LICENSE](LICENSE)。

### NPC simulation template (0.2)

`NPCHarness` builds on the existing engine and stores. Supply a pack with
registered `ActivityDef` instances, a snapshot store, event bus, seeded RNG,
two asynchronous host phases (`prepare`, `decide`), and a `Settlement`
adapter. The base commits under the same tick lock in this order: social
settlement, snapshot publication, resource publication, immediate events,
durable checkpoint, publication of transaction-local rows, then persistence
(including retention) and publication of pending observations. Domain queries
and row serialization stay in the adapters. Fixed operations reject overrides
when a subclass is defined. For a separate movement cadence, supply `Movement`
callbacks; the base reconciles, advances routes, invokes the arrival handler,
saves the snapshot, then publishes the batch under one lock.

`reconcile_snapshot` is the fixed entry point to the authoritative versioned
mirror, used under the world lock before changes. The adapter supplies its
storage-specific version tokens (which may be per record) and repairs the
snapshot in place. `save_snapshot` publishes that versioned state unchanged
apart from the supplied before-save projection; it does not independently
increment persisted versions or manufacture a second version stream. Hosts
with a versioned mirror call the same reconciliation entry at startup and
when preparing decision ticks, at their defined data visibility boundaries.

Subclasses customize activity selection, destinations, completion, need decay,
encounters, economy and persona construction. The default `persona_factory`
returns a shallow copy. The base stores the optional cognition provider for
host scheduling; it does not invoke external cognition as part of a tick.
### Economy plugin (0.4)

`world_harness.economy` is the deterministic economy plugin: inventory
containers with capacity and version reconciliation, production stations with
queueing, admission thresholds, reserve-on-start / deduct-on-complete crafting,
pause/resume, idempotent craft ids and exactly-once restart completion, plus
the efficiency-formula frame. Recipes, outputs, timings and thresholds are
DomainPack configuration, validated for reference integrity. Trading is a
formal plugin capability: listings, fills and a simplified AMM price pool,
dual-currency ledger with a non-convertibility guardrail, balance caps,
inequality-monitoring hooks and a visitor purchase channel. All economy
decisions are deterministic and tick-safe; hosts supply persistence through
the snapshot mirror.

### Optional cognition layer (0.3)

`world_harness.cognition` adds an optional LLM cognition layer: a JSON gateway with bounded retries, plan/reflection generation with output validation, and a director policy layer (quotas, audit rows without dialogue text, public-context filtering, rate limits, streaming with template fallback). Cognition is generated outside ticks and only read inside them, so deterministic tick trajectories are unaffected. AgentScope is exposed through a lazy optional adapter; the core package imports without it.

### Host template & town demo (1.0)

`world_harness.host` is the FastAPI host template (`pip install
world-harness[host]`): independent decision and movement clocks, snapshot
store assembly (in-memory / Redis / Postgres adapters), `/healthz` that does
not depend on cognition, `/snapshot`, and an SSE `/events` stream.
`load_domain_pack` validates the five-part DomainPack (map, activities,
values, economy, copy) with path-locating errors. `examples/town/` is the
second-instance proof: `VillagerHarness(NPCHarness)` residents with jobs and
routines, shop purchases through the EconomyPlugin trade interface, a
Director briefing, and a minimal page served by the host template. See
`docs/quickstart.md` and `docs/domain-pack.md`.
