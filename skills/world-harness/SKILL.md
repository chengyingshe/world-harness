# World Harness 接入 Skill

## 接入流程

1. 编写并加载 DomainPack：`map`、`activities`、`values`、`economy`、`copy` 五段必须通过 `load_domain_pack`。
2. 派生 `NPCHarness`，实现领域钩子：活动、决策、目的地、完成、需求衰减、相遇、经济和 persona。
3. 通过 `create_app(harness, HostConfig(...))` 使用 lifespan 装配宿主。决策时钟和移动时钟独立；`/events` 为 SSE，`/snapshot` 为快照，`/healthz` 不依赖认知；适配器可选内存、Redis、Postgres。
4. 在 tick 外生成认知计划，tick 内只读取计划。先锁定 fixture 和参考轨迹，再执行性能、B+C、宿主机 pytest 和容器 pytest。

## 钩子决策表

| 需求 | 实现位置 |
|---|---|
| 地图、活动名、价格、文案 | DomainPack |
| 行为决策、目的地、完成奖励 | `NPCHarness` 子类公开钩子 |
| 交易、库存、制作、初始余额 | `EconomyEngine`/`EconomyPlugin` 公开接口 |
| 简报与叙事 | `Director` 或注入的认知服务 |
| 引擎提交、移动、快照一致性 | 不覆盖基类固定操作 |

## 常见坑与不变量

- **窗口-量子对齐**：窗口至少两个决策量子；更短时登记 arrival，避免漏到达。
- **到达登记**：移动推进路径后调用 arrival 处理，再保存快照并发布；不能只改内存坐标。
- **认知注入点**：LLM/认知计划在 tick 外生成，tick 只消费只读数据。
- **预算调小**：不得把预算放大来通过门禁；随机使用稳定 domain/key。
- **公开接口**：demo 不导入私有成员、不复制提交逻辑；用 `seed_balance`、`create_order`、`fill_order` 等公开经济 API。

## 门禁命令与口径

```bash
python -m pip install -e '.[host]'
PYTHONPATH=src:. python -m examples.town
pytest -q
python tools/check-baseline.py --help
```

验收必须保留命令、exit code、原始 JSON/XML：fixture 参考轨迹逐字节一致；性能不超过固定阈值；B+C 使用两个种子并记录参与/产出带；宿主机和容器 pytest 均全绿。工具位于 `tools/`，容器是宿主缺可选依赖时的标准路径。

## 新游戏回答模板

新游戏先准备五段 DomainPack 和固定种子 fixture；再用子类钩子接入行为、移动和完成奖励，用 EconomyEngine 处理交易与库存，用 Director 生成简报；用 `create_app` 获得双时钟/SSE/健康检查；最后按上述门禁锁定轨迹、测性能、跑 B+C 与双方式测试。任何短窗口、到达、认知注入或预算问题都按不变量处理，而不是在基类 tick 中打补丁。
