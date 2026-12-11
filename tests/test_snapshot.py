import asyncio

from world_harness.snapshot import MemorySnapshotStore, filter_tombstones, read, sync


def test_filter_tombstones_is_pure_and_normalizes_json_keys():
    original = {1: {'ext': [1]}, '2': {}, 3: {}}
    deleted = {'1', 2}
    assert filter_tombstones(original, deleted) == {'3': {}}
    assert original == {1: {'ext': [1]}, '2': {}, 3: {}}
    assert deleted == {'1', 2}


def test_snapshot_helpers():
    async def run():
        store = MemorySnapshotStore()
        calls = []

        async def load():
            calls.append('load')
            return {'1': {}}

        async def persist():
            assert await store.get() == {'1': {}}
            calls.append('persist')
            return True

        async def publish(snapshot):
            assert await store.get() == snapshot
            calls.append('publish')

        assert await read(store, load) == await read(store, load) == {'1': {}}
        assert await sync(store, {'2': {}}, persist, publish) == {'2': {}}
        assert calls == ['load', 'persist', 'publish']
    asyncio.run(run())
