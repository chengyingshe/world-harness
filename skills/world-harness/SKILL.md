---
name: world-harness
description: 接入确定性的 world-harness 宿主、DomainPack 与小镇示例。
---

# World Harness 接入 Skill

## 目标

把新游戏接入确定性的 world-harness，而不复制引擎的锁、移动、快照或提交逻辑。先读 `docs/domain-pack.md` 的五段 schema，再用本页的钩子表和门禁命令落地。

## 接入流程

1. 从 `examples/town/domain_pack.json` 复制 DomainPack，补齐 `map`、`activities`、`values`、`economy`、`copy`，并用 `load_domain_pack(path)` 校验。
2. 派生 `NPCHarness`，实现活动、选择、目的地、完成、需求衰减、相遇、经济和 persona 钩子；只在钩子中放领域规则。
3. 通过 `create_app(harness, HostConfig(...))` 装配宿主。决策时钟和移动时钟独立；`/events` 是 SSE，`/snapshot` 是快照，`/healthz` 不依赖认知；用 integrations 注入账号、积分、统计和部署。
4. 在 tick 外生成认知计划并以只读数据注入。先锁定 fixture/reference，再运行轨迹、性能、B+C 双种子，以及宿主/容器 pytest。

## 钩子决策表

| 需求 | 实现位置 | 禁止事项 |
|---|---|---|
| 地图、活动名、价格、文案 | DomainPack | 不在 tick 中硬编码提交顺序 |
| 行为决策、目的地、完成奖励 | `NPCHarness` 公开钩子 | 不覆盖固定 `tick`/`advance_paths` |
| 交易、库存、制作、初始余额 | `EconomyEngine`/`EconomyPlugin` | 不直读私有 balances |
| 简报与叙事 | `Director` 或注入的认知服务 | 不把认知调用移入 tick |
| 移动、arrival、快照一致性 | 基类和宿主模板 | 不复制提交逻辑 |

## 常见坑与不变量

- **窗口-量子对齐**：窗口至少两个决策量子；预算只能调小，不能通过放大预算掩盖问题。
- **到达登记**：推进路径后调用 arrival 处理，再保存快照和发布；只改内存坐标会漏事件。
- **认知注入点**：LLM/认知计划在 tick 外生成，tick 只消费只读计划。
- **随机稳定性**：使用稳定 domain/key，固定种子才能逐 tick 比较。
- **公开接口**：使用 `seed_balance`、`balance`、`balances_for`、`create_order`、`fill_order` 等公开 API；不要导入私有成员、子模块实现或伪造 Redis/Settlement。

## 门禁命令与口径

```bash
python -m pip install -e '.[host]'
PYTHONPATH=src:. python -m examples.town
pytest -q
python tools/check-baseline.py --help
```

命令应保留原始 stdout/stderr、exit code 和 XML/JSON。fixture 与 reference 必须逐 tick/逐字节一致；性能不得超过固定阈值；B+C 必须使用种子 1130 和 1131 并记录参与/产出带与判定；宿主机和 Python 3.12 容器 pytest 均需全绿。宿主缺可选依赖时使用容器，不改生产代码凑过。

## 新游戏核对顺序

先定位 DomainPack 和 `load_domain_pack`，再定位子类的八个钩子；确认固定操作仍由 `src/world_harness/harness.py` 提供。然后检查 `create_app`、快照适配器和 SSE，确认认知生成发生在 tick 外。最后按门禁顺序保存证据，并复核店铺余额等可复算数字。

## 入口速查（与包现状一致，1.0）

- DomainPack 加载/校验：`from world_harness.host.domain import load_domain_pack, DomainPackError`（无 `world_harness.domain`）。
- 宿主装配：`from world_harness.host import HostConfig, create_app`；`create_app(harness, config=..., snapshot_store=...)` 装配双时钟、`/healthz`、`/snapshot`、`/events` SSE，快照 store 挂 `app.state.snapshot_store` 并回填 harness。
- 快照适配器：`world_harness.host` 的 `InMemorySnapshotStore` / `RedisSnapshotAdapter` / `PostgresSnapshotAdapter`。
- 第二实例参考：`examples/town/`（`VillagerHarness(NPCHarness)` + DomainPack JSON + `create_town_app()` 最小页面）；`PYTHONPATH=src:. python -m examples.town` 一局模拟店铺余额为 2，`examples/town/reference.json` 为参考轨迹。
- 文档：`docs/quickstart.md`（含国内 pip 镜像源）、`docs/domain-pack.md`。

## 已知限制（如实标注，不掩盖）

- 小镇 demo 无数据库：`Settlement` 的落库阶段为 noop、事件总线锁为内存实现；真实游戏须注入自己的 Settlement 适配器与带锁事件总线。demo 其余部分（DomainPack、钩子、EconomyPlugin 交易、Director 简报、宿主模板）均为真实公开接口。
- 宿主模板不内置账号/积分/访问统计，只经 `HostConfig.integrations` 预留接入点。
