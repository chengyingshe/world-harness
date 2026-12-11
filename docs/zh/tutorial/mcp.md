# 教程：MCP 与宿主接入

world-harness 提供真实的 stdio JSON-RPC MCP 服务。宿主实现 `HostAdapter`，服务默认只暴露宿主批准的只读工具。

## 宿主适配器

```python
from world_harness.host import HostConfig, create_app
from world_harness.mcp.adapter import HostAdapter
from world_harness.mcp.server import MCPServer

app = create_app(harness, config=HostConfig())
# HostAdapter 方法应连接到同一个序列化 harness。
server = MCPServer(host_adapter)
```

默认只读工具为 `world.state`、`world.agents`、`world.agent`、`world.trajectory` 和 `world.perf`。它们必须隐藏私有状态，不能直接修改权威快照。写工具单独受控：只有可信的本地适配器才应使用 `--allow-writes`，以启用 `world.command` 和 `world.tick`。

## 收件箱与 tick 边界

`world.command` 校验事件信封并把命令放入收件箱，不会立即改变世界。宿主在下一个序列化 tick 边界、持有 tick 锁时按到达顺序消费命令，并返回执行回执。`world.tick` 使用同一条流水线推进世界。这样 MCP 调用不会进入认知层，也不会绕过流水线修改快照。

## Claude Code 配置

将 Claude Code 指向真实模块入口和可信的适配器工厂：

```json
{
  "mcpServers": {
    "world-harness": {
      "command": "python",
      "args": ["-m", "world_harness.mcp.server", "--adapter", "my_host.mcp:make_adapter"]
    }
  }
}
```

适配器属于本地应用代码；不要为不可信客户端开启写权限。从源码目录运行时，请设置相应的 `PYTHONPATH`，或先安装此包。
