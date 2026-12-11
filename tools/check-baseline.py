"""Compare trajectory hashes and perf runs between two world snapshots.

Host-agnostic: tick counts, warmup and the perf threshold are flags,
so any host can reuse the same gate math. Defaults match the
reference host's formal run (1005 ticks, 5 warmup, 0.149196s median).
"""
import argparse
from itertools import zip_longest
import json
from pathlib import Path
import re
from statistics import median


def rows(path, ticks):
    values = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(values) == ticks, (str(path), len(values))
    for i, row in enumerate(values):
        assert set(row) == {'tick', 'hash'} and row['tick'] == i and re.fullmatch('[a-f0-9]{64}', row['hash']), (str(path), i)
    return values


def trajectory(a, b, *, ticks):
    differences = [{'baseline': left, 'candidate': right} for left, right in zip_longest(rows(a, ticks), rows(b, ticks)) if left != right]
    return dict(ticksCompared=ticks, identical=ticks - len(differences), differences=differences, matched=not differences)


def perf(path, *, ticks, warmup, threshold):
    d = json.loads(path.read_text())
    assert d['passed'] and d['executionCompleted'] and d.get('llmAttempts', 0) == 0
    measured = ticks - warmup
    ts = d['tickSeconds']; assert len(ts) == d['measuredTicks'] == measured and d['ticks'] == ticks
    s = sorted(ts); k = (len(s) - 1) * .95; lo = int(k)
    p95 = s[lo] + (s[lo + 1] - s[lo]) * (k - lo)
    assert median(ts) == d['tickMedian']
    half = measured // 2
    return dict(warmupTicks=warmup, measuredTicks=measured, median=median(ts), p95=p95, runnerNearestRankP95=d['tickP95'],
                halfMedians=[median(ts[:half]), median(ts[half:])],
                segment200Medians=[median(ts[i:i + 200]) for i in range(0, measured, 200)],
                threshold=threshold, passed=median(ts) <= threshold)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('kind', choices=('trajectory', 'perf'))
    p.add_argument('files', type=Path, nargs='+')
    p.add_argument('--ticks', type=int, default=1005)
    p.add_argument('--warmup', type=int, default=5)
    p.add_argument('--threshold', type=float, default=0.149196)
    a = p.parse_args()
    if a.kind == 'trajectory':
        result = trajectory(*a.files, ticks=a.ticks)
    else:
        result = perf(*a.files, ticks=a.ticks, warmup=a.warmup, threshold=a.threshold)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result.get('passed', result.get('matched')) else 1)
