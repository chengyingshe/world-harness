# Tutorial: MCP and host integration

world-harness includes a real stdio JSON-RPC MCP server. A host implements `HostAdapter`, while the server exposes only the host-approved read tools by default.

## Host adapter

```python
from world_harness.host import HostConfig, create_app
from world_harness.mcp.adapter import HostAdapter
from world_harness.mcp.server import MCPServer

app = create_app(harness, config=HostConfig())
# Implement HostAdapter methods against the same serialized harness.
server = MCPServer(host_adapter)
```

The default read-only tools are `world.state`, `world.agents`, `world.agent`, `world.trajectory`, and `world.perf`. They must redact private state and never mutate the authoritative snapshot. Write tools are separate: start the server with `--allow-writes` only for a trusted local adapter to enable `world.command` and `world.tick`.

## Inbox and tick boundary

`world.command` validates the event envelope and queues a command; it does not change the world immediately. The host consumes commands from its inbox at the next serialized tick boundary under the tick lock, in arrival order, and returns an execution receipt. `world.tick` advances that same pipeline. This keeps MCP calls outside cognition and prevents out-of-band snapshot mutation.

## Claude Code configuration

Point Claude Code at the real module entry point and a trusted adapter factory:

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

The adapter is local application code; do not enable writes for an untrusted client. For a source checkout, prefix the command with the appropriate `PYTHONPATH` or install the package first.
