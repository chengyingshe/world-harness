from types import SimpleNamespace

from world_harness import Registry, filter_candidates


def test_registration_and_gap_resolution():
    registry = Registry(lambda s: s == 'ready')
    registry.initialize(iter([{'id': 1, 'status': 'waiting'}]))
    assert registry.track_new([{'id': 5}, {'id': 4}, {'id': 5}]) == [4, 5]
    assert registry.gap_watch == {2: 0, 3: 0}
    assert registry.resolve_gaps({2: 'ready', 3: 'waiting'}) == [2]
    assert registry.pending_ids == {1, 3}
    assert registry.resolve_pending([3, 1]) == [3, 1]
    assert not registry.pending_ids


def test_gap_expires_only_after_limit():
    for limit, registry in [(100, Registry()), (2, Registry(gap_limit=2))]:
        registry.track_new([{'id': 2}])
        for _ in range(limit):
            registry.resolve_gaps({})
        assert registry.gap_watch == {1: limit}
        registry.resolve_gaps({})
        assert registry.gap_watch == {}


def test_tombstones_and_legacy_metadata():
    registry = Registry(agents={3: {}})
    registry.meta[1] = {}
    registry.pending_ids.add(1)
    registry.gap_watch[1] = 3
    assert registry.filter_candidates([1, 2, 2, 3], {1}) == [2]
    assert registry.filter_candidates([1], set()) == []
    assert not (registry.meta or registry.pending_ids or registry.gap_watch)
    state = SimpleNamespace(agents={}, _meta={1: {}}, _exp={1: 2}, _pending_ids={1}, _gap_watch={1: 3})
    assert filter_candidates(state, [1, 2, 2], {1}) == [2]
    assert not (state._meta or state._exp or state._pending_ids or state._gap_watch)
    assert filter_candidates(state, [1], set()) == [1]
