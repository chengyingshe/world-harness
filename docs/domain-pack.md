# DomainPack 与接入指南

DomainPack 把地图、行为、数值、经济和文案从引擎固定提交逻辑中分离出来。建议先复制 `examples/town/domain_pack.json`，再按本页逐项替换，并在提交前运行 `load_domain_pack`。

## 五段 schema

1. **map**：对象，包含正整数 `width`、`height` 和对象 `places`。地点值由游戏决定，但地图边界和地点表必须可序列化。
2. **activities**：非空字符串数组，或带非空 `key` 的对象数组。活动对象可携带目的地和完成规则所需的领域配置。
3. **values**：数值配置；布尔值不算数值。价格等约束在加载时校验，避免运行中出现不可复现状态。
4. **economy**：必须包含对象 `items` 与 `recipes`。初始余额、库存、订单和制作通过公开经济 API 操作。
5. **copy**：字符串到字符串的文案对象，供 Director/简报使用。

```python
from world_harness.host.domain import load_domain_pack, DomainPackError
try:
    pack = load_domain_pack("domain_pack.json")
except DomainPackError as exc:
    # exc 的消息包含 map.width、map.places 或 activities[1] 等路径
    raise
```

完整示例（即小镇 demo 的 `examples/town/domain_pack.json`，可直接复制改）：

```json
{"map": {"width": 8, "height": 8, "places": {"shop": [4, 4], "square": [3, 3]}},
 "activities": ["work", "shop", "social"],
 "values": {"decision_minutes": 30, "shop_price": 2},
 "economy": {"items": {"bread": {}}, "recipes": {}},
 "copy": {"work": "works", "shop": "shops", "social": "meets"}}
```

加载入口是 `world_harness.host.domain.load_domain_pack`（也经 `world_harness.host` 导出）；不存在 `world_harness.domain` 模块。

## 钩子清单与职责

`NPCHarness` 子类实现 `activities`、`choose_activity`、`destination`、`complete_activity`、`needs_decay`、`on_encounter`、`economy`、`persona_factory`。地图、活动、价格和文案放 DomainPack；行为决策、目的地和奖励放公开钩子；交易、库存、制作和初始余额使用 `EconomyEngine`/`EconomyPlugin`。简报由 Director 或注入的认知服务生成。

## 不变量（不可绕过）

- 基类固定 `tick`、`_commit_tick`、`advance_paths`、快照和提交顺序，不能覆盖。
- 决策窗口至少两个量子；短窗口登记 arrival，避免移动到达丢失。
- 移动推进路径后必须处理 arrival，随后保存快照并发布。
- 认知在 tick 外生成，tick 只读取只读计划；不得把 LLM/认知调用移入固定 tick。
- 预算只能调小，不能为通过性能门禁而放大；随机使用稳定 domain/key。

## 宿主装配与门禁

`create_app(harness, HostConfig(...))` 为决策和移动装配独立时钟，并提供 `/healthz`、`/snapshot`、`/events` SSE。快照可接内存、Redis 或 Postgres；账号、积分、访问统计和部署能力通过 integrations 注入。验收顺序是：安装 `python -m pip install -e '.[host]'`，运行 `pytest -q`，执行 fixture/reference 逐字节轨迹比对，测性能，运行 B+C 双种子，再以 Python 3.12 容器跑 pytest。每个门禁保留 stdout、stderr、exit code 和 XML/JSON；预期小镇店铺余额为 2。
