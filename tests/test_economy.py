import pytest
from world_harness import EconomyEngine, EconomyError, ProductionJob

CFG = {'capacity': {'bag': 3, 'perItem': 2}, 'workshop': {'stations': 2, 'queueCapacity': 1},
       'byproductChance': .03, 'recipes': {'jam': {'inputs': {'berry': 2}, 'minutes': 5, 'tier': 2}}}

def test_reservation_and_idempotent_completion():
    e = EconomyEngine(CFG); bag = {'berry': 2}; reserved = e.reserve(bag, 'jam')
    assert reserved == {'berry': 2} and bag == {}
    job = ProductionJob('c1', 'a', 'jam', 0)
    assert e.complete_once(job, bag) and not e.complete_once(job, bag)
    assert bag == {'jam': 1}

def test_invalid_recipe_and_queue_are_rejected():
    with pytest.raises(EconomyError): EconomyEngine({'recipes': {'x': {'inputs': {}, 'minutes': 1}}}).validate()
    e = EconomyEngine(CFG)
    assert e.station_assignment([(1, 'a'), (2, 'b'), (3, 'c')], {}) == ({'a': 0, 'b': 1}, ['c'])

def test_trade_balance_caps_and_double_fill():
    e = EconomyEngine(CFG); e.balances[('buyer', 'coins')] = 10
    order = e.create_order('seller', 'jam', 1, 5)
    assert e.fill_order(order.order_id, 'buyer').seller_id == 'seller'
    with pytest.raises(EconomyError): e.fill_order(order.order_id, 'buyer')

def test_pity_is_three_percent_and_sixteenth_guaranteed():
    e = EconomyEngine({**CFG, 'byproductChance': .03})
    assert e.pity_roll(15, 0.99) == (True, 0)
    assert e.pity_roll(0, 0.99) == (False, 1)
