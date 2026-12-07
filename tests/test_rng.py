from typing import get_type_hints

from world_harness.clock import game_time, weighted_pick as legacy_pick
from world_harness.rng import weighted_pick
from world_harness.types import GameTime


def test_clock_annotation_and_weighted_pick_reexport():
    assert get_type_hints(game_time)['return'] is GameTime
    assert legacy_pick is weighted_pick
    assert weighted_pick(3, ['a', 'b'], [3, 97]) == 'b'


def test_choice_and_shuffle_use_the_named_stream():
    from world_harness.rng import RngService

    rng = RngService(lambda domain, key: f'{domain}:{key}')
    values = list(range(10))
    assert rng.choice('move', 4, values) == rng.stream('move', 4).choice(values)
    expected = values[:]
    rng.stream('move', 4).shuffle(expected)
    assert rng.shuffle('move', 4, values) == expected
    assert values == list(range(10))
