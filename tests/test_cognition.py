import asyncio
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from world_harness.cognition.director import DirectorLimits, visitor_scope
from world_harness.cognition.gateway import LlmUnavailable
from world_harness.cognition.planner import Planner
from world_harness.cognition.reflector import Reflector


@pytest.mark.parametrize('mutation', ['short', 'activity', 'window', 'address', 'friend'])
def test_planner_rejects_invalid_plans(mutation):
    reference = [dict(start=f'{2*n:02}:00', end=f'{2*n+1:02}:59', activity='rest', label='Rest')
                 for n in range(12)]
    plan = deepcopy(reference)
    if mutation == 'short':
        plan.pop()
    else:
        key, value = {'activity': ('activity', 'unknown'), 'window': ('end', '23:59'),
                      'address': ('address', 'unknown'), 'friend': ('friendId', True)}[mutation]
        plan[0][key] = value
    gateway = SimpleNamespace(json=AsyncMock(return_value=({'plan': plan}, {})))
    planner = Planner(gateway, prompt='Make a plan')
    options = dict(reference=reference, activities={'rest'}, addresses={'home'}, friends={1})
    with pytest.raises(LlmUnavailable, match='invalid-plan'):
        asyncio.run(planner.generate({}, **options))
    gateway.json.return_value = ({'plan': reference}, {'prompt_tokens': 3})
    assert asyncio.run(planner.generate({}, **options)) == (reference, {'prompt_tokens': 3})


def test_reflection_budget_and_bounds():
    gateway = SimpleNamespace(json=AsyncMock(return_value=(dict(target_id=7, mood_delta=10, affinity_delta=-3), {})))
    reflector = Reflector(gateway, prompt='Reflect')
    async def run():
        value, _ = await reflector.reflect({}, [], [{'other_id': 7}], thought='fallback', attempts_today=0)
        assert (value.target_id, value.mood_delta, value.affinity_delta) == (7, 2, -.03)
        with pytest.raises(LlmUnavailable, match='budget'):
            await reflector.reflect({}, [], [], thought='fallback', attempts_today=1)
    asyncio.run(run())
    assert gateway.json.await_count == 1


def test_director_limits_and_identity():
    for key, oversized in [('cycle',2), ('briefing',13), ('comment',7), ('chat',301), ('ip',41)]:
        with pytest.raises(ValueError):
            DirectorLimits(**{key: oversized})
    assert visitor_scope('::ffff:192.0.2.1', 'secret') == visitor_scope('192.0.2.1', 'secret')
