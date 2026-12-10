# World Harness 快速开始

以下命令在干净的 Python 3.12 环境执行，预计 30 分钟内完成：

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
PYTHONPATH=src:. python -m examples.town
```

预期输出是一个包含 `residents: 6`、6 条事件、`briefing` 和居民余额的对象；购物居民余额从 20 变成 18，店铺余额为 6。该结果证明活动决策、EconomyEngine 交易和 Director 简报都被调用。

## DomainPack

JSON 必须包含 `map`、`activities`、`values`、`economy`、`copy` 五段。地图必须有正整数 `width`/`height` 与 `places` 对象；活动是非空字符串列表；经济段包含 `items` 和 `recipes` 对象；数值项为数字；文案键值均为字符串。使用 `load_domain_pack(path)`，错误会给出如 `map.width` 或 `activities[1]` 的定位。

## 接入宿主

实现 `NPCHarness` 子类的领域钩子，然后用 `create_app(harness, HostConfig(decision_seconds=180, movement_seconds=20))` 装配。决策 tick 与移动推进是独立时钟；`/events` 是 SSE，`/snapshot` 读取快照，`/healthz` 不依赖 cognition。快照可注入内存、Redis 或 Postgres 适配器。账号、积分、访问统计、部署使用 `HostConfig.integrations` 预留点。

## 不变量与门禁

不要覆盖固定的 `tick`、`advance_paths`、快照提交顺序；认知在 tick 外生成，tick 只读取计划；短窗口必须登记到达；随机使用稳定域/键。门禁顺序：`pytest -q`、锁定 fixture 与参考轨迹比对、性能基准、两种 B+C 种子，以及容器方式 pytest。宿主机缺可选依赖时用项目镜像执行容器门禁。
