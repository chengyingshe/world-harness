# 教程：最小多 agent 世界

本教程使用与 `examples/minimal_world.py` 相同的公共 API，然后将思路扩展到多个 agent。

## 一个确定性的 agent

```python
import asyncio
from examples.minimal_world import run, trajectory_hash

async def main():
    snapshot, events = await run(5)
    print(snapshot, trajectory_hash(snapshot, events))

asyncio.run(main())
```

使用 `PYTHONPATH=src:. python -m examples.minimal_world` 运行。该示例使用 `WorldClock`、`RngService`、`MemorySnapshotStore`、`TickContext` 和 `TickEngine.pipeline`。

## 添加 agent 和事件

handler 可以初始化多个记录，并为每次移动追加一个事件：

```python
async def move_agents(ctx):
    for agent_id in ("alice", "bob"):
        agent = ctx.snapshot.setdefault(agent_id, {"x": 0, "y": 0})
        step = ctx.rng.stream("move", f"{agent_id}:{ctx.data['tick']}").choice([(1, 0), (-1, 0)])
        agent["x"] += step[0]
        agent["y"] += step[1]
        ctx.events.append({"type": "moved", "actor": agent_id})
```

将 `(move_agents,)` 传给 `TickEngine.pipeline`。由于每个 stream 都有 agent 专属的 key，添加 Bob 不会重新排序 Alice 的随机流。

## 快照往返

管道运行后保存 `ctx.snapshot`。在新的运行中通过 `MemorySnapshotStore.get()` 加载，并比较 JSON 表示。对于生产适配器，还应比较适配器的版本令牌；持久化语义仍由宿主负责。
