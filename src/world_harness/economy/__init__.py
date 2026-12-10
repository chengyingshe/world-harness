"""Domain-neutral economy contracts and deterministic production/trading primitives.

The engine deliberately owns mechanism (reservation, queues, idempotent completion,
ledger guards); recipes and numeric values are supplied by a DomainPack.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Protocol
import hashlib
import math


@dataclass(frozen=True)
class Recipe:
    key: str
    inputs: dict[str, int]
    output: str
    duration_minutes: int
    cost: dict[str, float] = field(default_factory=dict)
    tier: int = 1


@dataclass
class ProductionJob:
    craft_id: str
    agent_id: str
    recipe: str
    started_at: float
    progress: float = 0.0
    state: str = "crafting"
    station: int | None = None
    reserved: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class TradeOrder:
    order_id: str
    seller_id: str
    item: str
    quantity: int
    price: int
    currency: str


class EconomyPlugin(Protocol):
    def target_recipe(self, agent): ...
    async def try_start(self, agent, ctx): ...
    async def complete(self, agent, ctx): ...
    async def release(self, agent, ctx) -> None: ...
    async def quote(self, request, ctx): ...
    async def trade(self, quote, ctx): ...
    async def ledger(self, entry, ctx) -> None: ...


class NullEconomy:
    def target_recipe(self, agent): return None
    async def try_start(self, agent, ctx): return None
    async def complete(self, agent, ctx): return []
    async def release(self, agent, ctx) -> None: return None
    async def quote(self, request, ctx): return None
    async def trade(self, quote, ctx): return None
    async def ledger(self, entry, ctx) -> None: return None


class EconomyError(ValueError): pass


class EconomyEngine:
    """Small deterministic reference implementation for DomainPacks and tests."""
    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.recipes = {k: Recipe(k, dict(v['inputs']), k, int(v['minutes']),
                                  dict(v.get('cost', {})), int(v.get('tier', 1)))
                        for k, v in config.get('recipes', {}).items()}
        cap = config.get('capacity', {})
        self.capacity, self.item_capacity = int(cap.get('bag', 30)), int(cap.get('perItem', 12))
        self.stations = int(config.get('workshop', {}).get('stations', 3))
        self.queue_capacity = int(config.get('workshop', {}).get('queueCapacity', 2))
        self.jobs: dict[str, ProductionJob] = {}
        self.orders: dict[str, TradeOrder] = {}
        self.balances: dict[tuple[str, str], int] = {}
        self.daily_volume: dict[tuple[str, str], int] = {}

    def validate(self) -> None:
        for key, r in self.recipes.items():
            if not key or not r.inputs or any(int(q) <= 0 for q in r.inputs.values()):
                raise EconomyError(f'invalid recipe: {key}')
            if r.duration_minutes <= 0 or r.tier < 1:
                raise EconomyError(f'invalid recipe timing/tier: {key}')
        if self.capacity <= 0 or self.item_capacity <= 0 or self.stations <= 0:
            raise EconomyError('capacity and station limits must be positive')

    @staticmethod
    def used_slots(bag): return sum(max(0, int(q)) for q in bag.values())
    def can_add(self, bag, item, quantity=1):
        return quantity >= 0 and self.used_slots(bag) + quantity <= self.capacity and bag.get(item, 0) + quantity <= self.item_capacity

    def reserve(self, bag, recipe: str) -> dict[str, int]:
        if recipe not in self.recipes: raise EconomyError(f'unknown recipe: {recipe}')
        r = self.recipes[recipe]
        if any(bag.get(k, 0) < q for k, q in r.inputs.items()):
            raise EconomyError('insufficient inputs')
        for k, q in r.inputs.items():
            bag[k] -= q
            if not bag[k]: del bag[k]
        return dict(r.inputs)

    def station_assignment(self, arrivals: list[tuple[float, str]], occupied: dict[str, int]):
        used = set(occupied.values()); result = dict(occupied)
        free = [s for s in range(self.stations) if s not in used]
        waiting = sorted((float(t), str(a)) for t, a in arrivals if str(a) not in result)
        for (_, aid), station in zip(waiting, free): result[aid] = station
        return result, [aid for _, aid in waiting[len(free):len(free)+self.queue_capacity]]

    def complete_once(self, job: ProductionJob, bag: dict[str, int], collection: dict[str, int] | None = None):
        if job.state == 'done': return False
        r = self.recipes[job.recipe]
        if r.tier < 3 and not self.can_add(bag, r.output): return False
        target = collection if r.tier >= 3 else bag
        target[r.output] = target.get(r.output, 0) + 1
        job.state = 'done'
        return True

    def pity_roll(self, misses: int, draw: float) -> tuple[bool, int]:
        chance = float(self.config.get('byproductChance', 0.03))
        hit = draw < chance or misses >= 15
        return hit, 0 if hit else misses + 1

    def create_order(self, seller_id, item, quantity, price, currency='coins') -> TradeOrder:
        if quantity <= 0 or price < 0: raise EconomyError('invalid order')
        oid = hashlib.sha256(f'{seller_id}:{item}:{quantity}:{price}:{currency}:{len(self.orders)}'.encode()).hexdigest()[:24]
        order = TradeOrder(oid, str(seller_id), item, int(quantity), int(price), currency)
        self.orders[oid] = order
        return order

    def fill_order(self, order_id, buyer_id, *, day=None, max_balance=10_000, daily_limit=10_000):
        order = self.orders.get(order_id)
        if not order: raise EconomyError('unknown or already filled order')
        if str(buyer_id) == order.seller_id: raise EconomyError('self trade')
        key = (str(buyer_id), order.currency)
        if self.balances.get(key, 0) < order.price: raise EconomyError('insufficient balance')
        if self.balances.get((order.seller_id, order.currency), 0) + order.price > max_balance:
            raise EconomyError('balance cap exceeded')
        day_key = (str(buyer_id), day or '')
        if self.daily_volume.get(day_key, 0) + order.price > daily_limit: raise EconomyError('daily limit exceeded')
        self.balances[key] -= order.price
        self.balances[(order.seller_id, order.currency)] = self.balances.get((order.seller_id, order.currency), 0) + order.price
        self.daily_volume[day_key] = self.daily_volume.get(day_key, 0) + order.price
        del self.orders[order_id]
        return order
