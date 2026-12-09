# mkfn-knapsack_blitz

[![bounty](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/aditisstillalive/mkfn-knapsack_blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/aditisstillalive/mkfn-knapsack_blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Entry for the make.fun bounty **0/1 Knapsack Blitz: Fastest Solver Wins**: exact optimal
0/1 knapsack values for a batch of cases, Python 3.13 standard library only.

`main.py` reads `/input/<id>.in` and writes `/output/<id>.out` (or `python3 main.py in out`).

## Method, chosen per case

| case shape | method |
|---|---|
| every usable item fits | sum of values |
| n·W small | capacity DP, whole row packed into one big int (SWAR max with guard bits) |
| n·ΣV small | value DP (min weight per value), packed the same way (SWAR min) |
| n ≤ 30 | meet in the middle: packed subset sums, sort, prefix max, bisect |

Before any of these:

- items heavier than W are dropped (when most are, by token length, before parsing),
  and items of value 0 are dropped;
- when n > W only the best ⌊W/w⌋ items of each weight are kept;
- **LP-bound variable fixing** (Dembo–Hammer): with r the critical item's density and
  D_j = v_j·w_c − v_c·w_j (exact integers), any solution that sets x_j against the sign
  of D_j is worth at most (U_LP·w_c − |D_j|)/w_c; items for which that is below the
  best greedy value + 1 are fixed, and the answer is max(greedy, fixed + optimum of the core).
  On random instances this leaves a core of a few items. The lower bound is the better of
  two greedies: plain density order, and one that takes the critical item and drops the
  least dense earlier items until it fits;
- before a DP, weights and W (capacity DP) or values (value DP) are divided by their
  common factor when it is above 1.

Among the methods a case allows, the cheapest estimated one runs (meet in the middle is
charged its per-item overhead too, so small cores go to the DP); DP field widths come
from the LP bound, not the value total.

Compiling the whole solver costs Python about 4 ms a run, more than most cases' own work.
So only the core (parsing, the capacity DP, the driver) is compiled up front; the other
solvers are kept as source text in `main.py` and compiled the first time a case needs one.
Nothing is cached or written besides the output. The version before this change is
tagged `pre-lazy`.

## Verifying

```
python3 tools/gen.py /tmp/kb 20 7 40   # hidden-suite-shaped tests, 20 small + 40 mid-size fuzz batches
python3 tools/check.py /tmp/kb         # compare with tools/ref.py (Pareto list + brute force), CPU per test
python3 tools/bench.py /tmp/kb 9       # steadier CPU timing: interleaved rounds, minimum per test
```

MIT licensed.
