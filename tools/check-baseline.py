"""Adapt v1.15 compare.py/perfcheck.py to hash rows and explicit input paths."""
import argparse
from itertools import zip_longest
import json
from pathlib import Path
import re
from statistics import median


def rows(path):
    values = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(values) == 1005, (str(path), len(values))
    for i, row in enumerate(values):
        assert set(row) == {'tick', 'hash'} and row['tick'] == i and re.fullmatch('[a-f0-9]{64}', row['hash']), (str(path), i)
    return values


def trajectory(a, b):
    differences = [{'baseline': left, 'candidate': right} for left, right in zip_longest(rows(a), rows(b)) if left != right]
    return dict(ticksCompared=1005, identical=1005-len(differences), differences=differences, matched=not differences)


def perf(path):
    d = json.loads(path.read_text())
    assert d['passed'] and d['executionCompleted'] and d['llmAttempts'] == 0
    ts = d['tickSeconds']; assert len(ts) == d['measuredTicks'] == 1000 and d['ticks'] == 1005
    s = sorted(ts); k = (len(s)-1)*.95; lo = int(k)
    p95 = s[lo] + (s[lo+1]-s[lo])*(k-lo)
    assert median(ts) == d['tickMedian']
    return dict(warmupTicks=5, measuredTicks=1000, median=median(ts), p95=p95, runnerNearestRankP95=d['tickP95'],
                halfMedians=[median(ts[:500]), median(ts[500:])],
                segment200Medians=[median(ts[i:i+200]) for i in range(0, 1000, 200)],
                threshold=0.149196, passed=median(ts)<=0.149196)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('kind', choices=('trajectory', 'perf')); p.add_argument('files', type=Path, nargs='+'); a = p.parse_args()
    result = (trajectory if a.kind == 'trajectory' else perf)(*a.files)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result.get('passed', result.get('matched')) else 1)
