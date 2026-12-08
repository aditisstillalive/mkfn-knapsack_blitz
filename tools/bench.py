# CPU-time benchmark, steadier than check.py: rounds interleave the entry and a
# do-nothing Python run, and each test reports its minimum over the rounds.
# usage: python3 tools/bench.py testdir [rounds] [entry.py ...]
import glob
import os
import resource
import subprocess
import sys

d = sys.argv[1]
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 9
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
entries = sys.argv[3:] or [os.path.join(root, 'main.py')]
py = 'python3.13'


def cpu(cmd):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    subprocess.run(cmd, check=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return (r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime)


tests = sorted(glob.glob(os.path.join(d, '*.in')))
best = {}
null = []
for _ in range(rounds):
    null.append(cpu([py, '-c', 'pass']))
    for e in entries:
        for t in tests:
            v = cpu([py, e, t, os.devnull])
            k = (e, t)
            best[k] = min(best.get(k, v), v)
n0 = min(null)
for e in entries:
    tot = 0.0
    row = []
    for t in tests:
        x = best[e, t] - n0
        tot += x
        row.append(f"{os.path.basename(t)[:-3]}={x * 1000:.1f}")
    print(f"{os.path.relpath(e, root)}: total {tot * 1000:.1f} ms | " + ' '.join(row))
print(f"null {n0 * 1000:.1f} ms")
