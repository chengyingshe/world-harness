import asyncio
import logging
from datetime import date
from types import SimpleNamespace

import pytest

from world_harness.events import (
    EventBus, MemoryEventBus, PersistBatchConfig, PublishBatchConfig,
    RedisEventBus, persist_batch, publish_batch,
)

LOG = logging.getLogger(__name__)


def test_event_buses_validate_and_copy():
    async def run():
        calls = []

        async def publish(*args):
            calls.append(args)

        assert EventBus is RedisEventBus
        redis = EventBus(SimpleNamespace(publish=publish), 'channel')
        memory = MemoryEventBus()
        for sink in (redis, memory):
            with pytest.raises(ValueError):
                await sink.publish({})
            await sink.publish({'type': 'note'})
        assert calls == [('channel', '{"type": "note"}')]
        event = {'type': 'nested', 'items': []}
        await memory.publish(event)
        event['items'].append(1)
        assert memory.events == [{'type': 'note'}, {'type': 'nested', 'items': []}]
    asyncio.run(run())


def test_batch_config_and_legacy_signatures():
    async def run():
        async def fetch(*args):
            assert args == ('query', [2, 3], date(2026, 1, 1), '00:00', 0)
            return [2, 3]

        pool = SimpleNamespace(fetch=fetch)
        clock = {'day': '2026-01-01', 'hhmm': '00:00'}
        batch = [1, 2, 3]
        rows = await persist_batch(pool, clock, batch, config=PersistBatchConfig('query', 2, True, LOG))
        assert rows == await persist_batch(pool, clock, batch, 'query', 2, strict=True, log=LOG)
        bus = MemoryEventBus()
        await publish_batch(bus, rows, str, config=PublishBatchConfig('batch', LOG))
        await publish_batch(bus, rows, str, envelope='batch', log=LOG)
        assert bus.events == [{'type': 'batch', 'events': ['2', '3']}] * 2
    asyncio.run(run())


@pytest.mark.parametrize('event', [{}, {'type': 3}, {'type': 'moved', 'tick': True},
                                   {'type': 'moved', 'tick': '1'}])
def test_invalid_envelope(event):
    from world_harness.events import validate_event

    with pytest.raises(ValueError):
        validate_event(event)
    validate_event({'type': 'moved', 'tick': 0})


def test_batch_rejects_invalid_envelope_before_calling_custom_sink():
    async def publish(event):
        pytest.fail('invalid event reached the sink')

    asyncio.run(publish_batch(SimpleNamespace(publish=publish), [1], str,
                              config=PublishBatchConfig(None, LOG)))
