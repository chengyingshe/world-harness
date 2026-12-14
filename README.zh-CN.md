# world-harness

[English](README.md) | [简体中文](README.zh-CN.md)

由 agent 驱动游戏使用的确定性世界运行时引擎。

world-harness 为模拟类游戏提供可复用的世界运行时机制：游戏时钟、网格寻路、增量注册表、事件发布、快照存储、序列化 tick 和确定性随机流。引擎不携带具体游戏语义：地图、地形、阶段标签、决策逻辑和事件反应全部由宿主注入。宿主实现 agent 决策；引擎负责推进、持久化和验证世界。

## 为什么需要它

agent 自主游戏真正困难的不是单个 agent 的决策，而是周围的世界：时间、移动、持久化、并发更新和可回放的确定性。world-harness 把这些机制实现一次，供不同宿主复用。

## 设计原则

- **运行时零依赖**：核心只使用 Python 标准库；宿主通过协议注入 Redis/Postgres 风格客户端。
- **确定性**：相同输入产生逐字节等价的轨迹；随机性由宿主提供的种子字符串派生。
- **策略注入**：地图、地形、阶段标签和事件反应留在宿主。
- **可验证**：轨迹等价与性能门禁让行为变化可度量。

## 架构

![world-harness agent harness 框架设计](docs/assets/architecture.png)

分工即设计：`NPCHarness` 固定世界怎么推进（tick 管线、提交顺序、确定性机制之上的快照/事件协议），宿主决定 agent 怎么想——通过子类钩子和装着地图、数值、文案的 `DomainPack` 配置包。认知层（planner/reflector/director）、经济插件与 FastAPI/MCP 宿主层都是可选的，且始终留在固定 tick 之外。

| 模块 | 职责 |
| --- | --- |
| `clock` | 纪元派生的游戏时间；阶段标签由宿主提供 `phase_for_hour`。 |
| `grid` | 四方向寻路、到达、移动插值和宿主地形策略。 |
| `registry` | 增量注册、未决缺口、待处理记录和墓碑。 |
| `events` | 事件持久化与批量发布；宿主反应留在核心之外。 |
| `snapshot` | 快照存储和版本感知适配器。 |
| `tick` | 序列化 tick、按序 handler 管道和 `TickContext`。 |
| `rng` | 确定性的 `random.Random` 流与 SHA-256 掷骰。 |
| `types` | `GameTime`、`Tile`、`Event`、`Snapshot` 等共享传输类型。 |
| `harness` | `NPCHarness`，固定 tick、移动、快照和提交顺序。 |
| `economy` | `EconomyPlugin`，提供库存、制作、订单和确定性交易。 |
| `host` | 可选 FastAPI 宿主模板、DomainPack 校验、SSE 和快照装配。 |
| `cognition` | 可选的 tick 外 planner、reflector、director 和 gateway 层。 |

## 快速开始

需要 Python 3.12 或更高版本。

```bash
pip install git+https://github.com/chengyingshe/world-harness.git
python -m pytest tests/
```

运行宿主模板和示例：

```bash
python -m pip install -e '.[host]'
PYTHONPATH=src:. python examples/minimal_world.py
PYTHONPATH=src:. python -m examples.town
```

`examples/minimal_world.py` 将确定性的五 tick 世界运行两次，并检查轨迹哈希一致。town demo 演示 `NPCHarness`、DomainPack 加载、移动、事件和经济插件。

## 二次开发 Skill

仓库包含一个用于扩展 agent 游戏的开发 Skill，覆盖确定性 tick、快照、回放、NPCHarness、DomainPack 和 MCP 接入。安装方式是将 `skills/world-harness` 复制到 `~/.claude/skills/` 或项目的 `.claude/skills/` 目录。实现宿主适配器前，请先阅读 `skills/world-harness/references/` 下的参考文档。

## MCP 与宿主接入

可选宿主层提供 `HostConfig` 和 `create_app`，包括 `/healthz`、`/snapshot` 及 SSE `/events`。只读世界检查应与写操作分权：写入排队到下一个 tick 边界，由宿主校验，再由序列化 harness 提交。MCP 适配器可以暴露同一组宿主能力，但不能把认知调用放进固定 tick。

## 文档

双语 Web 教程发布于 [world-harness 文档站](https://chengyingshe.github.io/world-harness/)。从[英文快速开始](https://chengyingshe.github.io/world-harness/en/quickstart/)或[中文快速开始](https://chengyingshe.github.io/world-harness/zh/quickstart/)开始。

## 采用者与路线图

**首个生产采用者** 将领域语义保留在适配层。1.1 包含 FastAPI 宿主模板、MCP stdio 服务、town demo 和接入文档；更早版本引入了 `NPCHarness`、DomainPack、可选认知层和经济插件。

## 贡献

请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)，运行测试套件与基线门禁，并保持宿主策略与确定性引擎机制分离。

## 许可

MIT © Maxime SHE。见 [LICENSE](LICENSE)。
