# 64-Grid Sudoku Sprint Solver

Fastest-possible 64-grid sudoku solver for the make.fun bounty
**64-Grid Sudoku Sprint** (objective: `code-fastest`).

[![make.fun](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)
[![rank](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/ImmanuelDeo/sudoku-sprint-solver/rank.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)
[![reward](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/ImmanuelDeo/sudoku-sprint-solver/reward.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)

## How it works

- Constraint propagation over row / column / box **bitmasks**: naked singles and hidden singles, applied to closure.
- **MRV** (minimum-remaining-values) depth-first backtracking on top of propagation.
- A flat **journal** with a per-branch mark records every mask/cell change, so a failed candidate is rolled back by truncating to that mark (never a blanket clear, which would undo the parent branch).
- Hot-path `divmod` replaced by precomputed per-cell row/col/box index tables (`RROW`, `RCOL`, `RBOX`).

## IO contract (matches the kit)

Reads the single case file `/input/<id>.in` (first line `N`, then `N` grids of
81 row-major digits, `0` = blank) and writes `N` solved 81-digit lines to
`/output/<id>.out`, in input order. Runs on Python 3.13, stdlib only.

## Benchmark (make.fun dev examples, this machine)

| case | time | result |
|---|---|---|
| ex1-brief | 0.04s | MATCH |
| ex2-brief | 0.03s | MATCH |
| p1-64-mixed | 0.16s | MATCH (cap 0.75s) |
| p2-40-search | 0.54s | MATCH (cap 2.00s) |

All four dev cases match the kit's official reference output.

## Run

```bash
python3 main.py   # MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR env-driven
```

## License

MIT © 2026 Immanuel Deo
