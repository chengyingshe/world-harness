# world-harness

Dependency-free runtime mechanisms for simulated worlds. Host policy (including
phase labels and the game epoch) is supplied by the consumer. Zoo uses a pinned
source snapshot while its existing Python 3.11 runtime is used for the unchanged
stage 0/1 comparison; the installable project targets Python 3.12 and newer.

The decision loop and movement scheduler are independent. At 12× game time,
20 real seconds equal 4 game minutes; 180 real seconds equal 36 game minutes.
The half-open 13:00–14:00 window aligns to the epoch-based movement quantum but
not the decision quantum. Host task startup phase can shift both grids; do not
infer actual launch times from arithmetic alone. `tools/sample-window.py` is
for read-only post-release verification, not deployment.
