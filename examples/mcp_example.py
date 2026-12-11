"""In-process MCP demonstration and an example HostAdapter factory."""
import asyncio
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import json

from world_harness import AsyncioLock, MemoryEventBus, MemorySnapshotStore, RngService, TickContext, TickEngine
from world_harness.mcp import CommandInbox
from world_harness.mcp.server import MCPServer


class MemoryHost:
    def __init__(self):
        self.store = MemorySnapshotStore()
        self.events = MemoryEventBus()
        self.inbox = CommandInbox(TickEngine(AsyncioLock()), RngService(lambda d, k: f'{d}:{k}'))
        self.trace = []

    async def get_snapshot(self):
        return await self.store.get() or {'agent-1': {'score': 0}}

    async def list_agents(self):
        return list(await self.get_snapshot())

    async def agent_state(self, id):
        return (await self.get_snapshot()).get(id)

    async def trajectory(self):
        return list(self.trace)

    async def perf_stats(self):
        return {'ticks': self.inbox.tick}

    async def enqueue_command(self, cmd):
        if cmd['type'] != 'award':
            raise ValueError('This demo only accepts award commands')
        return await self.inbox.enqueue_command(cmd)

    async def run_ticks(self, n):
        for _ in range(n):
            await self.inbox.run_tick(self.prepare, self.apply, self.commit)
        return {'tick': self.inbox.tick}

    async def prepare(self, tick):
        return TickContext(snapshot=await self.get_snapshot())

    async def apply(self, ctx, cmd, rng):
        ctx.snapshot['agent-1']['score'] += rng.randint(1, 6)

    async def commit(self, ctx):
        await self.store.save(ctx.snapshot)
        self.trace.append(await self.store.get())
        for event in ctx.events:
            await self.events.publish(event)


async def demo():
    host = MemoryHost()
    read_only = MCPServer(host)
    writable = MCPServer(host, allow_writes=True)

    async def request(server, method, **params):
        response = await server.handle(dict(jsonrpc='2.0', id=1, method=method, params=params))
        return response['result']

    for server in (read_only, writable):
        await request(server, 'initialize', protocolVersion='2025-06-18')
    initial = await request(read_only, 'tools/call', name='world.state')
    print('Read:', initial['content'][0]['text'])
    command = dict(name='world.command', arguments={'cmd': {'type': 'award'}})
    denial = await request(read_only, 'tools/call', **command)
    assert denial['isError']
    print('Denied:', denial['content'][0]['text'])
    receipt = await request(writable, 'tools/call', **command)
    assert json.loads(receipt['content'][0]['text'])['tick'] == 1
    assert await request(read_only, 'tools/call', name='world.state') == initial
    print('Receipt:', receipt['content'][0]['text'])
    await request(writable, 'tools/call', name='world.tick', arguments={'n': 1})
    assert host.events.events[0]['source'] == 'mcp'
    print('After tick:', await host.get_snapshot())


if __name__ == '__main__':
    asyncio.run(demo())
