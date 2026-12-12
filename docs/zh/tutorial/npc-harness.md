# 教程：NPCHarness 与 DomainPack

`NPCHarness` 负责序列化的 tick 和移动顺序。宿主提供存储、RNG、事件和结算回调；子类提供领域钩子。

## DomainPack

```python
from world_harness.host.domain import load_domain_pack
pack = load_domain_pack("examples/town/domain_pack.json")
```

五个必需部分是 `map`、`activities`、`values`、`economy` 和 `copy`。将数值配置和领域文本放在 pack 中，不要放进固定的引擎操作。

## 钩子

| 钩子 | 用途 |
| --- | --- |
| `activities` | 返回 `ActivityDef` 定义。 |
| `choose_activity` | 从计划和世界中选择活动。 |
| `destination` | 解析路线目的地。 |
| `complete_activity` | 产生完成事件和效果。 |
| `needs_decay` | 应用宿主特有的需求衰减。 |
| `on_encounter` | 产生社交相遇事件。 |
| `economy` | 返回 `EconomyPlugin` 或 `None`。 |
| `persona_factory` | 构造宿主 persona 副本。 |

不要覆盖 `tick`、`_tick_locked`、`_commit_tick`、`advance_paths`、`reconcile_snapshot`、`get_snapshot` 或 `save_snapshot`。认知在 tick 外生成，tick 内只读取它。
