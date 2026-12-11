from random import Random

import pytest

from world_harness.grid import WorldGrid, advance_movement, movement_position


@pytest.fixture
def grid():
    layers = {'collision': [[False] * 9 for _ in range(9)], 'terrain': [['land'] * 9 for _ in range(9)]}
    layers['collision'][4][4] = True
    world = {'width': 9, 'height': 9, 'version': 1, 'layers': layers,
             'addressTiles': {'home:rest': [[2, 2], [4, 4], [6, 6]]}}
    return WorldGrid(lambda: world, lambda _: 'home', bool, address_aliases={}, default_sector='home')


def test_movement_interpolates_and_arrives():
    route = [[3, 2], [4, 2]]
    assert movement_position([2, 2], route, 0, 1, 500) == ([2.5, 2.0], 0)
    assert movement_position([2, 2], route, 0, 1, 1500) == ([3.5, 2.0], 1)
    state = {'tile': [2, 2], 'pathStartedAt': 0, 'path': route, 'speed': 1}
    assert advance_movement(state, 1000) is False
    assert state['tile'] == [3, 2] and state['path'] == [[4, 2]]
    assert advance_movement(state, 2000) is True
    assert state['pos'] == [4.0, 2.0] and state['path'] == []


def test_route_nearest_and_spawn(grid, monkeypatch):
    monkeypatch.setattr('world_harness.grid.time.time', lambda: 42)
    assert grid.nearest_walkable((4, 4)) == (3, 3)
    assert grid.find_path((3, 4), [(6, 4)]) == [[3, 3], [4, 3], [5, 3], [5, 4], [6, 4]]
    assert grid.find_path((6, 4), [(6, 4)]) == []
    first = grid.spawn_state({}, Random(1))
    assert first == grid.spawn_state({}, Random(1))
    assert first == {'worldVersion': 1, 'tile': [2, 2], 'pos': [2.0, 2.0],
                     'path': [], 'pathStartedAt': 42000, 'speed': 2.5, 'facing': 'right'}


def test_path_uses_one_map_snapshot_and_nearest_has_radius_limit(grid):
    provider = grid.world_map
    calls = []

    def world():
        calls.append(True)
        return provider()

    grid.world_map = world
    assert grid.find_path((3, 4), [(6, 4)])
    assert len(calls) == 1
    assert grid.nearest_walkable((4, 4), max_radius=1) is None
    assert grid.nearest_walkable((4, 4), max_radius=2) == (3, 3)


def test_arena_fallback_uses_seeded_rng_and_warns(grid, caplog, monkeypatch):
    monkeypatch.setattr('world_harness.grid._FALLBACK_RNG', Random(0))
    reference = Random(0)
    choices = [[2, 2], [6, 6]]
    assert [grid.random_tile_in_arena('home', 'rest') for _ in range(4)] == [
        reference.choice(choices) for _ in range(4)]
    assert len(caplog.records) == 4
    caplog.clear()
    assert grid.random_tile_in_arena('home', 'rest', rng=Random(1)) == [2, 2]
    assert not caplog.records
