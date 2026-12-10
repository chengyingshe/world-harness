# DomainPack guide

A pack is five validated sections: `map`, `activities`, `values`, `economy`, and `copy`. Load JSON with `load_domain_pack`; errors include the section path. Data belongs in the pack; code belongs in an `NPCHarness` subclass. Economy uses the public `EconomyPlugin` interface. Window lengths must be at least two decision quanta or use arrival registration.

## Hooks and invariants

Override `activities`, `choose_activity`, `destination`, `complete_activity`, `needs_decay`, `on_encounter`, `economy`, and `persona_factory`. Never override fixed `tick`, `advance_paths`, snapshot methods, or commit ordering. Cognition is generated outside tick and injected as read-only plan data. Keep random streams domain/key seeded and all state changes in the serialized tick.
