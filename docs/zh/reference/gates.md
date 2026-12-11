# Gates

Run the test suite and baseline helper from the repository root:

```bash
pytest -q
python tools/check-baseline.py --help
PYTHONPATH=src:. python -m examples.town > town.json
```

`tools/check-baseline.py` compares a fixture/reference trajectory tick by tick and can run performance checks. Keep stdout, stderr, exit code, and XML/JSON artifacts for acceptance. Run the deterministic example twice when checking a change; identical inputs must produce identical output. Optional dependencies belong in the host or documentation environment, never in the core runtime dependency list.
