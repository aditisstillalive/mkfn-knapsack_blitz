# 0/1 Knapsack Blitz entry: exact optimal value per case, Python 3.13 stdlib only.
#
# Each case is solved by the cheapest exact method its bounds allow:
#   * all usable items fit        -> sum of their values
#   * capacity DP  (n*W small)    -> max-plus DP packed into one big int (SWAR)
#   * value DP     (n*V small)    -> min-weight DP packed into one big int (SWAR)
#   * meet in the middle (n<=30)  -> packed subset sums, sort, prefix max, bisect
# Big-int SWAR: each DP cell is a k-bit field with a guard bit on top; a whole
# row max/min is ~10 C-level big-int operations per item instead of W Python steps.
import sys


def cap_dp(ws, vs, W, V):
    """Best value with weight <= W. dp field c = best value with weight <= c."""
    k = V.bit_length() + 1          # values (and dp + v) stay below 2^(k-1)
    km1 = k - 1
    F = W + 1
    FULL = (1 << (k * F)) - 1
    ONES = FULL // ((1 << k) - 1)
    H = ONES << km1
    dp = 0
    for w, v in zip(ws, vs):
        s = ((dp + v * ONES) << (w * k)) & FULL
        g = ((dp | H) - s) & H      # guard set where dp >= s
        dp = s ^ ((dp ^ s) & (g - (g >> km1)))
    return dp >> (W * k)


def val_dp(ws, vs, W, V, S):
    """dp field j = min weight reaching value >= j; answer = last j with dp<=W."""
    INF = S + 1
    k = (INF + max(ws)).bit_length() + 1
    km1 = k - 1
    F = V + 1
    FULL = (1 << (k * F)) - 1
    ONES = FULL // ((1 << k) - 1)
    H = ONES << km1
    dp = INF * (ONES - 1)
    for w, v in zip(ws, vs):
        s = ((dp << (v * k)) + w * ONES) & FULL
        g = ((dp | H) - s) & H      # guard set where dp >= s -> take s
        dp = dp ^ ((dp ^ s) & (g - (g >> km1)))
    g = ((W * ONES | H) - dp) & H   # guard set where dp <= W (a prefix of j)
    return g.bit_count() - 1


def mitm(ws, vs, W, V):
    from _bisect import bisect_right
    from itertools import accumulate, repeat
    n = len(ws)
    h = n >> 1
    S = V.bit_length()
    M = (1 << S) - 1
    lim = (W << S) | M

    def half(a, b):
        L = [0]
        for i in range(a, b):
            d = (ws[i] << S) | vs[i]
            L += [y for x in L if (y := x + d) <= lim]
        L.sort()
        return L

    A = half(0, h)
    B = half(h, n)
    Bw = [x >> S for x in B]
    Bv = list(accumulate([x & M for x in B], max))
    best = 0
    for x in A:
        t = (x & M) + Bv[bisect_right(Bw, W - (x >> S)) - 1]
        if t > best:
            best = t
    return best


def reduce_by_weight(ws, vs, W):
    """Keep only the best floor(W/w) items of each weight w (exact for 0/1)."""
    groups = {}
    for w, v in zip(ws, vs):
        g = groups.get(w)
        if g is None:
            groups[w] = [v]
        else:
            g.append(v)
    nw = []
    nv = []
    for w, g in groups.items():
        c = W // w
        if len(g) > c:
            g.sort(reverse=True)
            del g[c:]
        nw += [w] * len(g)
        nv += g
    return nw, nv


def solve(ws, vs, W):
    if ws and max(ws) > W:
        keep = [i for i in range(len(ws)) if ws[i] <= W]
        ws = [ws[i] for i in keep]
        vs = [vs[i] for i in keep]
    S = sum(ws)
    V = sum(vs)
    if S <= W:
        return V
    if 0 in vs:
        keep = [i for i in range(len(vs)) if vs[i]]
        ws = [ws[i] for i in keep]
        vs = [vs[i] for i in keep]
        S = sum(ws)
        if S <= W:
            return V
    n = len(ws)
    if n > W:
        ws, vs = reduce_by_weight(ws, vs, W)
        n = len(ws)
        S = sum(ws)
        V = sum(vs)
        if S <= W:
            return V
    # cost estimates in big-int words touched (rough)
    INF = float('inf')
    cc = n * (W + 1) * (V.bit_length() + 1) if n * W <= 4_000_000 else INF
    vc = n * (V + 1) * ((S << 1).bit_length() + 1) if n * V <= 4_000_000 else INF
    mc = (1 << ((n + 1) >> 1)) * 400 if n <= 34 else INF
    if mc <= cc and mc <= vc:
        return mitm(ws, vs, W, V)
    if cc <= vc:
        return cap_dp(ws, vs, W, V)
    return val_dp(ws, vs, W, V, S)


def main():
    argv = sys.argv
    if len(argv) >= 3:
        src, dst = argv[1], argv[2]
    else:
        import os
        name = os.listdir('/input')[0]
        src = '/input/' + name
        dst = '/output/' + name[:-3] + '.out'
    with open(src, 'rb') as f:
        data = f.read().split()
    nums = list(map(int, data))
    T = nums[0]
    p = 1
    out = []
    for _ in range(T):
        n = nums[p]
        W = nums[p + 1]
        p += 2
        e = p + 2 * n
        out.append(solve(nums[p:e:2], nums[p + 1:e:2], W))
        p = e
    with open(dst, 'w') as f:
        f.write('\n'.join(map(str, out)) + '\n')


main()
