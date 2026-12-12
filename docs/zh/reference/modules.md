# 模块参考

| 模块 | 职责 | 公共入口 |
| --- | --- | --- |
| `clock` | 由纪元推导时间 | `WorldClock`、`game_time` |
| `grid` | 路由和移动 | `WorldGrid`、`advance_movement`、`movement_position` |
| `registry` | 注册与墓碑 | `initialize`、`track_new`、`resolve_gaps`、`resolve_pending`、`filter_candidates` |
| `events` | 事件发布 | `EventBus`、`persist_batch`、`publish_batch` |
| `snapshot` | 快照存储 | `SnapshotStore`、`MemorySnapshotStore`、适配器 |
| `tick` | 按序序列化 handler | `TickContext`、`TickEngine.pipeline` |
| `rng` | 隔离的确定性随机性 | `RngService.stream`、`RngService.roll` |
| `host` | Web 装配和 DomainPack | `HostConfig`、`create_app`、`load_domain_pack` |
| `harness` | 固定 NPC 生命周期 | `NPCHarness`、领域钩子 |
| `economy` | 库存、制作和交易 | `EconomyEngine`、`EconomyPlugin` |

最小用法：

```python
from world_harness import RngService, TickContext, TickEngine
rng = RngService(lambda domain, key: f"{domain}:{key}")
```

核心包没有运行时依赖。只有使用 FastAPI 和 Uvicorn 时才安装 `.[host]`。
