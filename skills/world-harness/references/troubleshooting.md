# Troubleshooting

- **Lock or ordering failures:** route all writes through the serialized harness. Do not add a second lock or commit path; keep arrival before save and publication.
- **Snapshot version errors:** load and save through the configured adapter, honor its version token, and reconcile before movement. Never edit the authoritative snapshot directly.
- **Tombstones returning:** ensure registry filtering removes deleted metadata and that the tombstone is persisted with the registry state.
- **Movement never arrives:** inspect the route, grid bounds, movement interpolation, and arrival registration. Updating only an in-memory coordinate skips arrival effects.
- **Non-deterministic output:** find global randomness, unstable dictionary/input ordering, wall-clock reads, and cognition calls inside ticks. Replace randomness with stable `RngService` domain/key pairs.
- **Performance regression:** run `tools/check-baseline.py` with its performance options, compare the first failing tick, and keep output artifacts. Do not hide a regression by changing the threshold.
- **MCP command appears ignored:** confirm writes are enabled, the command passes event validation, and a subsequent `world.tick` consumes the inbox at the serialized boundary.
- **DomainPack validation failure:** use the reported field path; check all five required sections and the shape rules in `domain-pack.md`.
