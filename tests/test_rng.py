from typing import get_type_hints

from world_harness.clock import game_time, weighted_pick as legacy_pick
from world_harness.rng import weighted_pick
from world_harness.types import GameTime


def test_clock_annotation_and_weighted_pick_reexport():
    assert get_type_hints(game_time)['return'] is GameTime
    assert legacy_pick is weighted_pick
    assert weighted_pick(3, ['a', 'b'], [3, 97]) == 'b'
