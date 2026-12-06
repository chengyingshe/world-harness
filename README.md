# world-harness

面向模拟世界的零依赖运行时内核：时钟、网格寻路、注册表、事件发布、快照存储与序列化 tick 机制。宿主应用只提供策略（阶段标签、游戏纪元、种子格式、决策体），内核不携带任何具体游戏的语义。

本仓库从 [doodle-zoo](https://github.com/chengyingshe/doodle-zoo)（涂鸦动物园）的动物自主生活运行时中提取而来，提取全程以逐 tick 轨迹等价（1005/1005）与性能门禁验收，保证宿主行为零回归。

> **English summary** — world-harness is a dependency-free runtime kernel for simulated worlds: epoch-derived clock arithmetic, grid routing, an incremental registry, event publication, snapshot storage, deterministic RNG streams, and serialized ticks. Host applications inject all policy (phase labels, epoch, seed formatting, decision bodies); the kernel carries no game-specific semantics. It was extracted from the doodle-zoo simulation runtime under a byte-identical trajectory gate (1005/1005 ticks) and a formal performance gate, so host behavior is provably unchanged.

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
| `host` | 示例装配：决策协程与独立移动调度双时钟 |

设计要点：

- **零依赖**：仅标准库；Redis / Postgres 客户端由宿主以鸭子类型注入。
- **确定性**：相同输入产生逐字节相同的轨迹；所有随机性经宿主种子字符串派生。
- **策略注入**：地图、地形、阶段标签、事件反应等全部留在宿主，内核只保留机制。

## 快速开始

要求 Python ≥ 3.12。

```bash
pip install .            # 或 pip install world-harness（发布后）
python -m pytest tests/  # 内核等价性测试
```

最小装配示例（宿主提供 tick 体）：

```python
from world_harness.tick import TickEngine, TickContext

engine = TickEngine(redis_client, lock_key="world:tick")

async def my_tick(ctx: TickContext) -> None:
    ...  # 宿主决策逻辑

# await engine.run(interval=180, tick_locked=lambda: TickEngine.pipeline(ctx, (my_tick,)))
```

## 与 doodle-zoo 的关系

doodle-zoo 是本内核的第一个宿主：zoo 以固定提交的 wheel（构建时 sha256 校验）消费内核，动物语义（物种、行为、地图策略）全部留在 zoo 侧适配层。提取分阶段进行，每阶段以同一套闸门验收：基线轨迹逐 tick 等价、正式性能中位数门、B+C 双种子仿真、双方式 pytest。

双时钟说明（zoo 装配）：决策循环与移动调度相互独立。12× 游戏时间下，20 真实秒 = 4 游戏分钟，180 真实秒 = 36 游戏分钟。半开区间 13:00–14:00 窗口与纪元派生的移动量子对齐、但不与决策量子对齐；宿主任务启动相位会平移两条网格，不要仅凭算式推断实际启动时刻。`tools/sample-window.py` 用于发布后只读抽查，不是部署工具。

## 路线图

- 阶段 1（当前）：内核机制提取，宿主组合消费。
- 阶段 2：将组合消费提升为可继承的 `NPCHarness` 基类（钩子方法 + 默认实现）。
- 阶段 3–5：插件化能力包、经济/交易接口、多宿主验证。

## 许可

MIT © Maxime SHE。见 [LICENSE](LICENSE)。
