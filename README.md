# Futoshiki Blitz: Fastest Inequality Grid Solver

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/huttey/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/huttey/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Bounty: https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989

Referral: https://make.fun/r/rsq9xkyh

## How it works

Each cell keeps its possible values as a bitmask. A work queue propagates
only real changes: a cell reduced to one value removes it from its row and
column, and every inequality `a < b` trims `b` to values above `min(a)` and
`a` to values below `max(b)` — including the ends, so chain bounds carry
through empty cells. Hidden singles (a value with one home in a row or
column, found with bit-parallel tallies) are forced at every node. Search
branches on the cell with fewest candidates, least-constraining value first,
copying the small domain list per branch. Lookup tables for mask
population/min/max keep propagation branch-light.

## How to run

Grading route: reads the single `.in` file in `$MAKEFUN_INPUT_DIR`
(fallback `/input`) and writes the matching `.out` in
`$MAKEFUN_OUTPUT_DIR` (fallback `/output`).

```sh
python3 -P -s main.py
```

Local check with no input directory present reads stdin and writes stdout:

```sh
python3 -P -s main.py < sample.txt
```

Input: `T`, then per puzzle `N K`, `N` rows of givens (0 = empty), and `K`
inequality lines `r1 c1 r2 c2` meaning `grid[r1][c1] < grid[r2][c2]`.
Output: each solved grid as `N` lines of space-separated numbers, in input
order. Python 3.13 standard library only, single file, no network.
