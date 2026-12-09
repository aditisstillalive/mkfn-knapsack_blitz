# 0/1 Knapsack Blitz entry: exact optimal value per case, Python 3.13 stdlib only.
#
# Each case is solved by the cheapest exact method its bounds allow:
#   * all usable items fit        -> sum of their values
#   * capacity DP  (n*W small)    -> max-plus DP packed into one big int (SWAR)
#   * value DP     (n*V small)    -> min-weight DP packed into one big int (SWAR)
#   * meet in the middle (n<=34)  -> packed subset sums, Pareto prune, C-level bisect
# Big-int SWAR: each DP cell is a k-bit field with a guard bit on top; a whole
# row max/min is ~10 C-level big-int operations per item instead of W Python
# steps. Fields are stored reversed (cell c at field W-c), so "cell c-w moves to
# cell c" is a right shift that drops the cells below w by itself.
#
# Compiling all of this costs Python ~4 ms on every run, more than most cases'
# own work, so only the core below is compiled up front. The other solvers are
# kept as source text in this file (SRC) and compiled the first time a case
# needs one (need()); nothing is cached or written anywhere.
import sys
from itertools import compress

_FIELDS = {}


def fields(k, F):
    """(ONES, H): a 1 in the low bit / the guard bit of each of F k-bit fields."""
    r = _FIELDS.get((k, F))
    if r is None:
        ONES = ((1 << (k * F)) - 1) // ((1 << k) - 1)
        r = _FIELDS[k, F] = (ONES, ONES << (k - 1))
    return r


def cap_dp(ws, vs, W, U):
    """Best value with weight <= W. Cell c = best value with weight <= c.
    U >= every kept cell (an upper bound on the optimum) and >= every value, so
    kept cells stay below 2^(k-1) and the cells the shift drops cannot carry."""
    k = U.bit_length() + 1
    km1 = k - 1
    ONES, H = fields(k, W + 1)
    dp = 0
    for w, v in zip(ws, vs):
        t = (dp + v * ONES) >> (w * k)   # cell c <- dp[c-w] + v, cells c<w <- 0
        d = (dp | H) - t                 # per field: 2^(k-1) + dp - t, no borrow
        g = d & H                        # guard set where dp >= t
        dp = t + (d & (g - (g >> km1)))  # t + (dp - t where dp >= t) = max
    return dp & ((1 << km1) - 1)         # field 0 is cell W


MAXW = 10 ** 12


def solve(wt, vt, W):
    """wt, vt: the case's weight and value tokens (str)."""
    n = len(wt)
    if W >= n * MAXW:                    # every item fits whatever its weight
        return sum(map(int, vt))
    if n >= 256 and W < 10 ** 10:
        wt, vt = need('prefilter')(wt, vt, W)
        if not wt:
            return 0
    ws = list(map(int, wt))
    if max(ws) > W:
        keep = list(map(W.__ge__, ws))
        ws = list(compress(ws, keep))
        if not ws:
            return 0
        vt = compress(vt, keep)
    vs = list(map(int, vt))
    V = sum(vs)
    if sum(ws) <= W:
        return V
    if W * len(ws) <= 2048:              # tiny: planner costs more than the DP
        return cap_dp(ws, vs, W, V)
    if 0 in vs:
        ws = list(compress(ws, vs))
        vs = list(compress(vs, vs))
        if sum(ws) <= W:
            return V
    return need('dispatch')(ws, vs, W, V, V, True)


def need(name):
    """The solver `name`, compiled from SRC into this module on first use."""
    f = _G.get(name)
    if f is None:
        exec(SRC[name], _G)
        f = _G[name]
    return f


_G = globals()
SRC = {}

SRC['prefilter'] = r'''
def prefilter(wt, vt, W):
    """Drop weight tokens longer than W's digits unparsed, when a sample of 32
    says many items are too heavy; else leave the case as it is."""
    le = len(str(W)).__ge__
    if sum(map(le, map(len, wt[:32]))) < 24:
        keep = list(map(le, map(len, wt)))
        return list(compress(wt, keep)), list(compress(vt, keep))
    return wt, vt
'''

SRC['dispatch'] = r'''
from math import gcd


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


def dispatch(ws, vs, W, V, U, top):
    n = len(ws)
    if n > W:
        ws, vs = reduce_by_weight(ws, vs, W)
        n = len(ws)
        if sum(ws) <= W:
            return sum(vs)
        V = sum(vs)
        if U > V:
            U = V
    # rough cost in big-int bits touched; MITM in packed subset sums
    BIG = 1 << 62
    wb = (W + MAXW).bit_length() + 1
    vmax = max(vs)
    cc = n * (W + 1) * (max(U, vmax).bit_length() + 1) if n * W <= 4_000_000 else BIG
    vc = n * (U + 1) * wb if n * U <= 4_000_000 else BIG
    mc = (1 << ((n + 1) >> 1)) * 400 if n <= 34 else BIG
    best = min(cc, vc, mc)
    if top and best > 30_000:
        lb, base, cws, cvs, Wr, Ur = need('fix_by_bound')(ws, vs, W)
        if not cws:
            return lb
        if sum(cws) <= Wr:
            r = base + sum(cvs)
        else:
            Vr = sum(cvs)
            r = base + dispatch(cws, cvs, Wr, Vr, min(Vr, Ur), False)
        return r if r > lb else lb
    # MITM also pays a few microseconds per item (~7000 units more than a DP),
    # which decides small cores; a solver not compiled yet also pays its compile
    # (~0.39 ms MITM, ~0.17 ms value DP; a unit is ~0.35 ns). n > 34 cannot reach
    # a leaf per RULES; if it did, the smaller DP below stays exact.
    vc += 0 if 'val_dp' in _G else 500_000
    if n <= 34 and mc + 7000 * n + (0 if 'mitm' in _G else 1_100_000) < min(cc, vc):
        return need('mitm')(ws, vs, W, V)
    g = gcd(*vs) if cc > vc else gcd(*ws)  # DP: a common factor shrinks the row
    if g > 1:
        if cc > vc:
            return g * need('val_dp')(ws, list(map(g.__rfloordiv__, vs)), W, U // g)
        return cap_dp(list(map(g.__rfloordiv__, ws)), vs, W // g, max(U, vmax))
    if cc < vc or (cc == vc and W <= U):
        return cap_dp(ws, vs, W, max(U, vmax))
    return need('val_dp')(ws, vs, W, U)
'''

SRC['fix_by_bound'] = r'''
def fix_by_bound(ws, vs, W):
    """LP-bound variable fixing (Dembo-Hammer). r = critical item density v_c/w_c.
    For every feasible x and any r >= 0:  sum v x <= sum_{D>0} D/w_c + r W  with
    D_j = v_j w_c - v_c w_j, and forcing x_j against the sign of D_j costs |D_j|/w_c.
    Items whose forcing would drop the bound below LB+1 (LB = greedy value) are
    fixed. Returns (lb, base, core_ws, core_vs, W', U') with
    answer = max(lb, base + opt(core, W')) and opt(core, W') <= U'."""
    items = sorted(zip(ws, vs), key=lambda t: (t[1] << 64) // t[0], reverse=True)
    rem = W
    lb = 0
    i = 0
    for w, v in items:
        if w > rem:
            break
        rem -= w
        lb += v
        i += 1
    cw, cv = items[i]
    rem2 = rem - cw                      # second way: take the critical item, drop
    lb2 = lb + cv                        # the least dense prefix items until it fits
    j = i
    while rem2 < 0:
        j -= 1
        w, v = items[j]
        rem2 += w
        lb2 -= v
    for w, v in items[i + 1:]:           # greedy keeps filling: a feasible LB
        if w <= rem:
            rem -= w
            lb += v
        if w <= rem2:
            rem2 -= w
            lb2 += v
    if lb2 > lb:
        lb = lb2
    D = [v * cw - cv * w for w, v in items]
    UW = sum(d for d in D if d > 0) + cv * W
    thr = UW - (lb + 1) * cw
    if thr < 0:                          # greedy already meets the bound
        return lb, 0, None, None, 0, 0
    base = 0
    Wr = W
    cws = []
    cvs = []
    for (w, v), d in zip(items, D):
        if d > thr:
            base += v
            Wr -= w
        elif -d <= thr:
            cws.append(w)
            cvs.append(v)
    if Wr < 0:                           # no feasible x obeys every fix: lb is optimal
        return lb, 0, None, None, 0, 0
    return lb, base, cws, cvs, Wr, UW // cw - base
'''

SRC['val_dp'] = r'''
def val_dp(ws, vs, W, V):
    """Cell j = min weight reaching value >= j, for j = 0..V with V >= the optimum;
    answer = last j with cell <= W. Cells hold min(weight, W+1): W+1 stands for
    "too heavy", and min with it keeps that exact for every cell that matters."""
    INF = W + 1
    k = (INF + max(ws)).bit_length() + 1
    km1 = k - 1
    ONES, H = fields(k, V + 1)
    dp = INF * (ONES >> k)             # reversed: field V-j is cell j; cell 0 = 0
    for w, v in zip(ws, vs):
        t = (dp >> (v * k)) + w * ONES  # cell j <- dp[j-v] + w (dp[<0] = 0)
        d = (dp | H) - t
        g = d & H                       # guard set where dp >= t -> take t
        dp -= d & (g - (g >> km1))
    g = ((W * ONES | H) - dp) & H       # guard set where cell <= W (j = 0..ans)
    return g.bit_count() - 1
'''

SRC['mitm'] = r'''
from _bisect import bisect_right
from _operator import add, gt
from itertools import accumulate, repeat


def mitm(ws, vs, W, V):
    n = len(ws)
    h = n >> 1
    S = V.bit_length()
    M = (1 << S) - 1
    lim = (W << S) | M

    band = M.__and__
    sh = S.__rrshift__

    def half(a, b):
        # sorted packed (weight << S | value) subset sums of items a..b-1 with weight
        # <= W. Pruned to the Pareto front (value rising with weight) while pruning
        # pays; on strongly correlated items almost nothing is dominated, so stop.
        L = [0]
        prune = True
        for i in range(a, b):
            d = (ws[i] << S) | vs[i]
            L += map(d.__add__, L[:bisect_right(L, lim - d)])  # sums that still fit
            L.sort()                     # two sorted runs: timsort merges in O(n)
            if prune:
                m = len(L)
                vals = list(map(band, L))
                L = list(compress(L, map(gt, vals, accumulate(vals, max, initial=-1))))
                if m > 512 and len(L) * 10 > m * 9:
                    prune = False
        return L

    A = half(0, h)
    B = half(h, n)
    Bw = list(map(sh, B))
    Bv = [0]
    Bv += accumulate(map(band, B), max)  # Bv[i] = best value among the i lightest
    return max(map(add, map(band, A),
                   map(Bv.__getitem__, map(bisect_right, repeat(Bw), map(W.__sub__, map(sh, A))))))
'''


def main():
    argv = sys.argv
    if len(argv) >= 3:
        run(argv[1], argv[2])
    else:                                # every case file mounted (one per run)
        import os
        for name in os.listdir('/input'):
            if name.endswith('.in'):
                run('/input/' + name, '/output/' + name[:-3] + '.out')


def run(src, dst):
    with open(src) as f:
        tok = f.read().split()
    p = 1
    out = []
    for _ in range(int(tok[0])):
        n = int(tok[p])
        W = int(tok[p + 1])
        p += 2
        if n:
            e = p + 2 * n
            out.append(solve(tok[p:e:2], tok[p + 1:e:2], W))
            p = e
        else:
            out.append(0)
    with open(dst, 'w') as f:
        f.write('\n'.join(map(str, out)) + '\n')


if __name__ == '__main__':
    main()
