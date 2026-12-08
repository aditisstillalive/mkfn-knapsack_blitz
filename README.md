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

Items heavier than W and items of value 0 are dropped first; when n > W only the best
⌊W/w⌋ items of each weight are kept. Among the methods a case allows, the cheapest
estimated one runs.

## Verifying

```
python3 tools/gen.py /tmp/kb 20      # hidden-suite-shaped tests + 20 fuzz batches
python3 tools/check.py /tmp/kb       # compare with tools/ref.py (Pareto list + brute force), CPU per test
```

MIT licensed.
