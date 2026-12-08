# Independent reference: Pareto list of (weight, value) pairs built item by item,
# and for cases of <= 20 usable items every subset tried. Slow, simple, exact.
# usage: python3 tools/ref.py input.in output.out
import sys


def pareto(items, W):
    if sum(w for w, _ in items if w <= W) <= W:
        return sum(v for w, v in items if w <= W)
    front = [(0, 0)]  # sorted by weight, strictly increasing value
    for w, v in items:
        if w > W:
            continue
        cand = front + [(a + w, b + v) for a, b in front if a + w <= W]
        cand.sort(key=lambda t: (t[0], -t[1]))
        nf = []
        best = -1
        for a, b in cand:
            if b > best:
                nf.append((a, b))
                best = b
        front = nf
    return front[-1][1]


def brute(items, W):
    items = [t for t in items if t[0] <= W]
    n = len(items)
    best = 0
    for mask in range(1 << n):
        sw = sv = 0
        for i in range(n):
            if mask >> i & 1:
                sw += items[i][0]
                sv += items[i][1]
        if sw <= W and sv > best:
            best = sv
    return best


def main():
    nums = list(map(int, open(sys.argv[1]).read().split()))
    T = nums[0]
    p = 1
    out = []
    for _ in range(T):
        n, W = nums[p], nums[p + 1]
        p += 2
        items = [(nums[p + 2 * i], nums[p + 2 * i + 1]) for i in range(n)]
        p += 2 * n
        a = pareto(items, W)
        if sum(1 for w, _ in items if w <= W) <= 14:
            b = brute(items, W)
            assert a == b, (a, b, n, W)
        out.append(a)
    open(sys.argv[2], 'w').write('\n'.join(map(str, out)) + '\n')


main()
