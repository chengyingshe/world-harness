# NPCHarness hooks

`NPCHarness` fixes the serialized lifecycle. Subclasses may implement these public hooks:

| Hook/signature | Default or purpose | Rewrite when |
| --- | --- | --- |
| `activities() -> list[ActivityDef]` | Returns activity definitions from the host pack. | The game adds activities or routes. |
| `choose_activity(agent, plan, world) -> str` | Uses the default `DecisionPolicy`. | Domain policy selects differently. |
| `destination(agent, activity, world) -> list or None` | Resolves an activity route. | Destinations depend on domain state. |
| `complete_activity(agent, activity, ctx) -> list` | Emits completion effects/events. | Activities have custom effects. |
| `needs_decay(agent, minutes) -> None` | No-op default. | Needs change with elapsed game time. |
| `on_encounter(a, b, ctx) -> list` | Empty event list default. | Social encounters need reactions. |
| `economy() -> EconomyPlugin | None` | Returns `None`. | The host enables inventory/trade. |
| `persona_factory(data) -> dict` | Copies the data dictionary. | The host needs a persona representation. |

Do not override fixed operations: `tick`, `_tick_locked`, `_commit_tick`, `advance_paths`, `reconcile_snapshot`, `get_snapshot`, and `save_snapshot`. Do not call cognition or an LLM inside a tick. Use public APIs and let the base class preserve lock, arrival, save, and publication order.
