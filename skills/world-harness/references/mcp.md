# MCP integration

The stdio server is the real module `world_harness.mcp.server`. A local `HostAdapter` implements `get_snapshot`, `list_agents`, `agent_state`, `enqueue_command`, `run_ticks`, `trajectory`, and `perf_stats` against the same serialized harness.

Read-only tools are enabled by default:

- `world.state`
- `world.agents`
- `world.agent`
- `world.trajectory`
- `world.perf`

Write tools are explicit and bounded: `world.command` queues a validated command and `world.tick` advances serialized ticks. Start with `--allow-writes` only for a trusted local adapter. Read methods must redact private state and never mutate the authoritative snapshot.

Commands go through the inbox. `world.command` validates and queues an event envelope, then returns a receipt for the next tick; it does not change the world immediately. At the next locked tick boundary, queued commands are consumed in sequence order, applied to an isolated context, and committed with the regular pipeline. This prevents out-of-band snapshot mutation and keeps cognition outside the tick.

Claude Code configuration:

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

Install the package first or set the appropriate `PYTHONPATH` for a source checkout. Never enable writes for an untrusted client.
