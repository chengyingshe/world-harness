# world-harness 接入 Skill

## 流程

1. 从 `DomainPack` 开始：地图、活动、数值、经济、文案五段均通过 `load_domain_pack` 校验。
2. 派生 `NPCHarness`，实现 `activities`、活动目的地/完成、需求衰减、相遇、经济和 persona 钩子；禁止覆盖固定的 `tick`、`advance_paths`、`save_snapshot` 与提交顺序。
3. 用 `create_app` 装配双时钟宿主、快照适配器和 SSE。账号、积分、访问统计、tag 部署只接入 `HostConfig.integrations`，宿主不内置账号。
4. 在 tick 外产生认知计划；tick 内只消费计划。先锁定 fixture/参考轨迹，再跑性能、B+C 和双方式 pytest。

## 钩子决策表

| 需求 | 正确位置 |
|---|---|
| 地图、活动名、价格、文案 | DomainPack |
| 单游戏行为、目的地、完成奖励 | NPCHarness 子类公开钩子 |
| 交易/库存/制作等跨游戏机制 | `EconomyPlugin`/`EconomyEngine` |
| 简报/叙事 | `Director`（或注入的认知服务） |
| 引擎提交、移动、快照一致性 | 不覆盖基类固定操作 |

## 关键不变量与常见坑

- 窗口必须与量子对齐；窗口短于两个量子时使用到达登记，否则会漏掉到达。
- 移动先推进路径，再登记 arrival，再保存并发布；不要只修改内存坐标。
- 认知注入点在 tick 外，绝不把 LLM 调用放进 tick。
- 预算只能调小，不能为通过门禁调大；随机数必须用域与稳定键。
- demo 只能使用公开接口，不能导入私有成员或复制引擎内部提交逻辑。

## 门禁命令

```bash
python -m pip install -e .
PYTHONPATH=src:. python -m examples.town
pytest -q
python tools/check-baseline.py --help
```

新游戏接入的最小验收是：六类（或相应规模）fixture 事件可复现、轨迹逐字节等价、性能不超过基线、B+C 两种种子均记录参与/产出带，宿主机和容器 pytest 均通过。
