# Tutorial: MCP and host integration

The host template is the integration boundary for tools and agents. `create_app` exposes health, snapshots, and an event stream.

```python
from world_harness.host import HostConfig, create_app
app = create_app(harness, config=HostConfig())
```

Use separate capabilities for read-only inspection and writes. Read tools may call `/snapshot` or a domain query. Write tools should validate input, place it in an inbox, and let the next serialized tick consume it. Never mutate the authoritative snapshot from an out-of-band tool.

## Claude Code configuration example

Point an MCP client at an adapter owned by your host application, for example:

```json
{
  "mcpServers": {
    "world-harness": {
      "command": "python",
      "args": ["-m", "my_host.mcp_server"]
    }
  }
}
```

The adapter should expose only the host's approved operations and redact private state. Event delivery remains ordered at tick boundaries; `/events` is an SSE stream for host subscribers, not a replacement for snapshot persistence.
