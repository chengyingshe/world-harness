import json
import runpy
from pathlib import Path

import pytest

perf = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'tools/check-baseline.py'))['perf']


def test_perf_can_omit_host_specific_measurement(tmp_path):
    path = tmp_path / 'perf.json'
    metrics = dict(passed=True, executionCompleted=True, ticks=2, measuredTicks=2,
                   tickSeconds=[.01, .02], tickMedian=.015, tickP95=.02)
    for extra in ({}, {'llmAttempts': 0}):
        path.write_text(json.dumps(metrics | extra))
        assert perf(path, ticks=2, warmup=0, threshold=.05)['passed']
    path.write_text(json.dumps(metrics | {'llmAttempts': 1}))
    with pytest.raises(AssertionError):
        perf(path, ticks=2, warmup=0, threshold=.05)
