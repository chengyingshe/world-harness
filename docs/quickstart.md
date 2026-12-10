# World Harness 快速开始

本页展示从零安装、运行小镇 demo、编写 DomainPack，以及执行验收门禁。命令在仓库根目录运行；支持 Python 3.12。

## 安装与运行

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[host]'
PYTHONPATH=src:. python -m examples.town
```

国内网络访问默认 PyPI 索引缓慢或不可达时，给 pip 加镜像源（其余命令不变）：

```bash
python -m pip install -i https://mirrors.aliyun.com/pypi/simple/ -e '.[host]'
```

期望输出为 JSON：`residents` 为 6，包含 6 条事件和简报；购物居民的余额从 20 变为 18，`balances.shop` 为 2。相同代码和种子每次输出一致。

## 跑起宿主模板（最小页面 + 事件流）

```bash
PYTHONPATH=src:. python -m uvicorn examples.town.app:create_town_app --factory --port 8000
```

打开 `http://127.0.0.1:8000/` 看小镇地图地点与事件流（页面每 5 秒刷新）；`GET /api/overview` 返回地图与事件 JSON，`GET /healthz` 健康检查（不依赖认知），`GET /snapshot` 当前快照，`GET /events` 是 SSE 事件流（决策 tick 与移动推进都会推送）。

## 接入一个新游戏

先建立 DomainPack JSON，必须有 `map`、`activities`、`values`、`economy`、`copy` 五段，然后加载并校验：

```python
from world_harness.host.domain import load_domain_pack
pack = load_domain_pack("domain_pack.json")
```

`map.width`/`height` 是正整数，`places` 是对象；活动是非空字符串或带非空 `key` 的对象；`values` 只接受数值配置且布尔值不是数值；`economy.items` 和 `economy.recipes` 必须是对象；`copy` 是字符串到字符串的对象。非法输入抛出 `DomainPackError`，错误包含字段路径。

派生 `NPCHarness` 实现领域钩子：`activities`、`choose_activity`、`destination`、`complete_activity`、`needs_decay`、`on_encounter`、`economy`、`persona_factory`。不要覆盖基类固定的 `tick`、`advance_paths`、快照和提交顺序。交易、库存和制作通过 `EconomyEngine`/`EconomyPlugin` 的公开方法完成。

## 不变量

- 决策窗口至少覆盖两个决策量子；短窗口必须使用 arrival registration。
- `advance_paths` 推进路径后登记 arrival，再保存快照并发布事件。
- 认知计划在 tick 外生成，tick 内只消费只读计划，不能把认知调用塞进固定 tick。
- 预算只能调小；随机流必须使用稳定的 domain/key。
- 固定 tick、移动、快照提交顺序由宿主模板负责，领域适配器只实现钩子。

## 宿主模板

用 `create_app(harness, HostConfig(...))` 装配决策时钟和独立移动时钟。宿主提供 `/healthz`（不依赖认知）、`/snapshot` 和 `/events` SSE；快照适配器可选内存、Redis 或 Postgres，账号、积分和访问统计经 `HostConfig.integrations` 注入。

## 闸门套件

```bash
pytest -q
python tools/check-baseline.py --help
PYTHONPATH=src:. python -m examples.town > town.json
```

先锁定 fixture/reference，再逐 tick 比对；随后测性能（固定阈值）、用种子 1130/1131 运行 B+C，最后保存宿主机和 Python 3.12 容器的 pytest stdout、exit code 与 XML。测试台缺可选依赖时使用容器，不要修改生产代码绕过门禁。小镇 demo 的验收预期是店铺余额 2。
