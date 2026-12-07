import asyncio
import io
import json
from random import Random
from types import SimpleNamespace

import pytest

from world_harness import AsyncioLock, RngService, TickContext, TickEngine
from world_harness.mcp import CommandInbox
from world_harness.mcp.server import MCPServer


async def request(server, method, **params):
    reply = await server.handle(dict(jsonrpc='2.0', id=1, method=method, params=params))
    return reply['result']


async def connect(server):
    result = await request(server, 'initialize', protocolVersion='2025-06-18')
    assert result['protocolVersion'] == '2025-06-18'
    assert 'tools' in result['capabilities']


def test_read_tools_and_write_denial():
    async def run():
        async def snapshot():
            return {'a': {'x': 1}}

        host = SimpleNamespace(get_snapshot=snapshot)
        server = MCPServer(host)
        await connect(server)
        tools = (await request(server, 'tools/list'))['tools']
        assert [t['name'] for t in tools] == ['world.state', 'world.agents', 'world.agent',
                                              'world.trajectory', 'world.perf']
        result = await request(server, 'tools/call', name='world.state')
        assert json.loads(result['content'][0]['text']) == {'a': {'x': 1}}
        for name in ['world.command', 'world.tick']:
            denial = await request(server, 'tools/call', name=name)
            assert denial['isError'] and '--allow-writes' in denial['content'][0]['text']
    asyncio.run(run())


def test_receipts_order_commands_on_tick_and_retry_failed_commit():
    async def run():
        trace, events = [], []
        inbox = CommandInbox(TickEngine(AsyncioLock()), RngService(lambda d, k: f'{d}:{k}'))

        async def prepare(number):
            return TickContext(snapshot={'trace': []})

        async def apply(ctx, cmd, rng):
            ctx.snapshot['trace'].append((cmd['type'], rng.randrange(100)))

        async def commit(ctx):
            trace.extend(ctx.snapshot['trace'])
            events.extend(ctx.events)

        async def failed_commit(ctx):
            raise RuntimeError('commit failed')

        async def ticks(n):
            return [await inbox.run_tick(prepare, apply, commit) for _ in range(n)]

        server = MCPServer(SimpleNamespace(enqueue_command=inbox.enqueue_command, run_ticks=ticks), allow_writes=True)
        await connect(server)
        tools = (await request(server, 'tools/list'))['tools']
        assert [t['name'] for t in tools][-2:] == ['world.command', 'world.tick']
        for invalid in ({}, {'type': 1}, {'type': 'open', 'tick': True}):
            bad = await request(server, 'tools/call', name='world.command', arguments={'cmd': invalid})
            assert bad['isError']
        for i, kind in enumerate(['open', 'close'], 1):
            reply = await request(server, 'tools/call', name='world.command', arguments={'cmd': {'type': kind}})
            assert json.loads(reply['content'][0]['text']) == dict(accepted=True, sequence=i, tick=1)
        assert trace == events == []
        with pytest.raises(RuntimeError):
            await inbox.run_tick(prepare, apply, failed_commit)
        assert inbox.tick == 0
        reply = await request(server, 'tools/call', name='world.tick', arguments={'n': 2})
        assert json.loads(reply['content'][0]['text']) == [1, 2]
        assert trace == [(kind, Random(f'mcp:{(1, i)}').randrange(100))
                         for i, kind in enumerate(['open', 'close'], 1)]
        assert [(event['source'], event['tick'], event['sequence']) for event in events] == [('mcp', 1, 1), ('mcp', 1, 2)]
    asyncio.run(run())


def test_stdio_uses_one_json_object_per_line_and_ignores_notifications():
    stdin = io.StringIO('not json\n'
                        '{"jsonrpc":"2.0","id":42,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}\n'
                        '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
                        '{"jsonrpc":"2.0","id":43,"method":"tools/list"}\n')
    stdout = io.StringIO()
    asyncio.run(MCPServer(SimpleNamespace()).serve(stdin, stdout))
    parse_error, init, tools = map(json.loads, stdout.getvalue().splitlines())
    assert parse_error['error']['code'] == -32700
    assert init['id'] == 42
    assert tools['id'] == 43 and len(tools['result']['tools']) == 5
