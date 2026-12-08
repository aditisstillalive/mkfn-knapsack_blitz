# Generates test batches shaped like the hidden suite described in RULES.txt
# (h01..h10) plus seeded random fuzz batches (z*) mixing every case kind.
# usage: python3 tools/gen.py outdir [fuzz_batches] [seed]
import os
import random
import sys

R = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 7)


def write(path, cases):
    with open(path, 'w') as f:
        f.write(f"{len(cases)}\n")
        for W, items in cases:
            f.write(f"{len(items)} {W}\n")
            f.writelines(f"{w} {v}\n" for w, v in items)


def rnd(n, wlo, whi, vlo, vhi):
    return [(R.randint(wlo, whi), R.randint(vlo, vhi)) for _ in range(n)]


def h_edges():
    big = 10**12
    return [
        (0, []), (5, []), (0, [(1, 5), (2, 6)]), (3, [(4, 10), (9, 20)]),
        (8, [(8, 13)]), (9, [(3, 0), (2, 0)]), (12, [(4, 7)] * 4),
        (10, [(6, 30), (5, 24), (5, 24)]), (6, [(3, 10), (4, 12)]),
        (10**18, [(big, 10**9), (big - 1, 10**9 - 1), (1, 0)]),
        (2 * big, [(big, 10**9)] * 3), (3 * big, [(big, 10**9), (big, 10**9 - 1), (big - 1, 1)]),
        (2500000000000, [(1000000000000, 3), (1000000000000, 2), (700000000000, 2), (800000000000, 1), (600000000000, 1)]),
        (10**12, rnd(20, 10**11, 10**12, 10**8, 10**9)),
        (50, [(R.randint(1, 30), R.randint(0, 10)) for _ in range(30)]),
        (1, [(1, 0), (1, 1), (2, 5)]),
    ]


def h_small():
    out = []
    for _ in range(1500):
        n = R.randint(1, 12)
        out.append((R.randint(0, 60), rnd(n, 1, 40, 0, 100)))
    return out


def h_allfit():
    a = rnd(15000, 1, 10**12, 0, 10**9)
    b = rnd(15000, 1, 10**12, 0, 10**9)
    c = rnd(10000, 1, 9 * 10**11, 0, 10**9) + rnd(5000, 9 * 10**11 + 1, 10**12, 0, 10**9)
    R.shuffle(c)
    # third case: W = 9e11, all items of weight <= 9e11 must fit: rescale them
    light = [t for t in c if t[0] <= 9 * 10**11]
    s = sum(w for w, _ in light)
    c = [((max(1, w * 9 * 10**11 // s // 2)), v) if w <= 9 * 10**11 else (w, v) for w, v in c]
    return [(sum(w for w, _ in a), a), (10**18, b), (9 * 10**11, c)]


def h_sparse():
    items = rnd(250, 1, 4000, 0, 10**9) + rnd(19750, 4001, 10**12, 0, 10**9)
    R.shuffle(items)
    return [(4000, items)]


def h_mixed():
    out = []
    for _ in range(10):
        out.append((R.randint(200, 500), rnd(R.randint(40, 80), 1, 500, 0, 10**9)))
    for _ in range(10):
        items = rnd(R.randint(40, 80), 10**8, 10**12, 0, 10)
        out.append((sum(w for w, _ in items) // 2, items))
    for _ in range(10):
        items = rnd(R.randint(12, 26), 10**8, 10**12, 0, 10**9)
        out.append((sum(w for w, _ in items) // 2, items))
    for _ in range(10):
        items = rnd(R.randint(50, 300), 1, 10**12, 0, 10**9)
        out.append((R.choice([10**18, sum(w for w, _ in items)]), items))
    return out


def h_mitm():
    out = []
    for n, corr in ((26, False), (28, True), (30, False)):
        items = []
        for _ in range(n):
            w = R.randint(10**11, 10**12)
            v = min(10**9, max(10**8, w // 1000 + R.randint(-1000, 1000))) if corr else R.randint(10**8, 10**9)
            items.append((w, v))
        S = sum(w for w, _ in items)
        out.append((S * R.randint(40, 60) // 100, items))
    return out


def h_corr():
    items = []
    for _ in range(150):
        w = R.randint(1, 4000)
        items.append((w, w + 800 + R.randint(-5, 5)))
    return [(8000, items)]


def h_dense():
    return [(60, rnd(20000, 1, 60, 0, 10**9))]


def h_practice():
    out = []
    for _ in range(20):
        W = R.randint(500, 800)
        out.append((W, rnd(R.randint(80, 120), 1, W // 2, 0, 10**6)))
    return out


def h_values():
    out = []
    for _ in range(2):
        items = rnd(500, 10**9, 10**12, 1, 4)
        out.append((sum(w for w, _ in items) * 3 // 10, items))
    return out


def fuzz():
    out = []
    for _ in range(R.randint(50, 200)):
        kind = R.randrange(6)
        if kind == 0:  # small capacity
            n = R.randint(0, 40)
            W = R.randint(0, 80)
            out.append((W, rnd(n, 1, R.choice([5, 20, 100]), 0, R.choice([1, 10, 10**9]))))
        elif kind == 1:  # small values, huge weights
            n = R.randint(1, 60)
            items = rnd(n, 1, 10**12, 0, R.choice([1, 3, 10]))
            out.append((R.randint(0, sum(w for w, _ in items)), items))
        elif kind == 2:  # mitm
            n = R.randint(0, 20)
            items = rnd(n, 1, 10**12, 0, 10**9)
            out.append((R.randint(0, max(1, sum(w for w, _ in items))), items))
        elif kind == 3:  # all fit
            items = rnd(R.randint(0, 30), 1, 10**6, 0, 10**9)
            out.append((sum(w for w, _ in items) + R.randint(0, 5), items))
        elif kind == 4:  # duplicates, equal items
            w, v = R.randint(1, 10), R.randint(0, 10)
            out.append((R.randint(0, 50), [(w, v)] * R.randint(0, 30)))
        else:  # exact-fit traps
            items = rnd(R.randint(1, 16), 1, 30, 1, 50)
            out.append((sum(w for w, _ in R.sample(items, R.randint(1, len(items)))), items))
    return out


def correlated(n, R_, kind):
    """Classic hard knapsack families on weights 1..R_."""
    out = []
    for _ in range(n):
        w = R.randint(1, R_)
        if kind == 'unc':
            v = R.randint(1, R_)
        elif kind == 'weak':
            v = max(0, w + R.randint(-R_ // 10, R_ // 10))
        elif kind == 'strong':
            v = w + R_ // 10
        elif kind == 'inv':
            v = R.randint(1, R_)
            w = v + R_ // 10
        elif kind == 'ssum':
            v = w
        else:  # almost equal weights
            w = R.randint(R_, R_ + R_ // 50)
            v = R.randint(1, R_)
        out.append((w, v))
    return out


def fuzz_mid():
    """Mid-size cases where the bound-fixing reduction and every DP path run."""
    out = []
    for _ in range(R.randint(4, 10)):
        kind = R.choice(['unc', 'weak', 'strong', 'inv', 'ssum', 'ae'])
        pick = R.randrange(3)
        if pick == 0:   # capacity DP sized
            n = R.randint(20, 150)
            items = correlated(n, R.choice([50, 300, 1000]), kind)
            W = sum(w for w, _ in items) * R.randint(5, 60) // 100
            W = min(W, 4000)
        elif pick == 1:  # value DP sized: tiny values, huge weights
            n = R.randint(20, 200)
            items = [(R.randint(1, 10**12), R.randint(0, R.choice([2, 5, 10]))) for _ in range(n)]
            W = sum(w for w, _ in items) * R.randint(10, 70) // 100
        else:            # meet in the middle sized
            n = R.randint(14, 24)
            items = [(w * 10**7 + R.randint(0, 10**7), v * 10**5) for w, v in correlated(n, 1000, kind)]
            W = sum(w for w, _ in items) * R.randint(20, 70) // 100
        out.append((W, items))
    return out


def main():
    d = sys.argv[1]
    os.makedirs(d, exist_ok=True)
    gens = [h_edges, h_small, h_allfit, h_sparse, h_mixed, h_mitm, h_corr, h_dense, h_practice, h_values]
    for i, g in enumerate(gens, 1):
        write(os.path.join(d, f"h{i:02d}.in"), g())
    for j in range(int(sys.argv[2]) if len(sys.argv) > 2 else 0):
        write(os.path.join(d, f"z{j:03d}.in"), fuzz())
    for j in range(int(sys.argv[4]) if len(sys.argv) > 4 else 0):
        write(os.path.join(d, f"m{j:03d}.in"), fuzz_mid())


main()
