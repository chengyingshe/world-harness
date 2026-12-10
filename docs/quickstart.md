# World Harness 快速开始

以下命令在干净的 Python 3.12 环境执行：

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[host]'
PYTHONPATH=src:. python -m examples.town
```

输出是 JSON 对象，包含 `residents: 6`、6 条事件、简报和余额；购物居民从 20 变为 18，店铺余额为 2。

## DomainPack 编写指南

配置必须包含 `map`、`activities`、`values`、`economy`、`copy` 五段。地图的 `width`/`height` 是正整数，`places` 是对象；活动是非空字符串或带 `key` 的对象；经济必须提供 `items` 与 `recipes` 对象；数值不得为布尔值或负店铺价格；文案键和值均为字符串。使用 `load_domain_pack(path)`，所有错误均包含如 `map.width`、`map.places` 或 `activities[1]` 的定位。

## 钩子和不变量

实现 `NPCHarness` 的 `activities`、`choose_activity`、`destination`、`complete_activity`、`needs_decay`、`on_encounter`、`economy`、`persona_factory`。不要覆盖固定的 `tick`、`advance_paths`、快照或提交顺序。窗口必须与决策量子对齐；短窗口要登记到达；移动推进路径后登记 arrival；认知在 tick 外注入；随机流使用稳定域和 key；交易通过 `EconomyEngine` 的公开接口完成。

## 宿主与门禁

`create_app(harness, HostConfig(...))` 使用 lifespan 装配决策/移动双时钟，提供 `/healthz`、`/snapshot`、`/events` SSE。快照可使用内存、Redis 或 Postgres 适配器。门禁顺序：`pytest -q`、fixture/参考轨迹逐字节比对、性能、B+C 两种种子、容器 pytest；通用工具位于 `tools/`。
