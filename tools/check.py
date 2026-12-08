# Runs main.py on every <dir>/*.in, compares with <dir>/*.ref (made by ref.py when
# missing) and prints CPU seconds per test (child user+sys, Python start included)
# next to a do-nothing Python run's cost.
# usage: python3 tools/check.py testdir [python]
import glob
import os
import resource
import subprocess
import sys

d = sys.argv[1]
py = sys.argv[2] if len(sys.argv) > 2 else 'python3.13'
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cpu(cmd):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    subprocess.run(cmd, check=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return (r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime)


null = min(cpu([py, '-c', 'pass']) for _ in range(5))
bad = 0
tot = 0.0
for f in sorted(glob.glob(os.path.join(d, '*.in'))):
    ref = f[:-3] + '.ref'
    if not os.path.exists(ref):
        subprocess.run([py, os.path.join(root, 'tools', 'ref.py'), f, ref], check=True)
    out = f[:-3] + '.got'
    t = min(cpu([py, os.path.join(root, 'main.py'), f, out]) for _ in range(3)) - null
    tot += t
    ok = open(out).read().split() == open(ref).read().split()
    bad += not ok
    print(f"{os.path.basename(f):12s} {'ok ' if ok else 'BAD'} {t*1000:8.1f} ms")
print(f"null {null*1000:.1f} ms  total net {tot*1000:.1f} ms  failures {bad}")
sys.exit(1 if bad else 0)
