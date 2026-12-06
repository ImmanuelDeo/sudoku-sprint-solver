#!/usr/bin/env python3
"""The 64-Grid Sudoku Sprint solver (make.fun, code-fastest).

Reads the single case file in /input/ (first line N, then N lines of 81
row-major digits, 0 = blank) and writes the N solved grids to
/output/<case-id>.out, one 81-digit line per grid, in input order.

Algorithm: constraint propagation over row/column/box bitmasks -- naked
singles (a cell left with one candidate) and hidden singles (a digit with
one place left in a unit) -- then MRV depth-first backtracking.  A flat
journal records every mask/cell change with a per-branch mark, so a failed
candidate is rolled back by truncating the journal to that mark rather than
clearing it (which would undo the parent branch too).
"""
import os
import sys

FULL = 0x1FF  # candidates 1..9 as bits 0..8

# Precomputed row / col / box index per cell -- keeps divmod out of the hot path.
RROW = [i // 9 for i in range(81)]
RCOL = [i % 9 for i in range(81)]
RBOX = [(i // 27) * 3 + (i % 9) // 3 for i in range(81)]

# PEERS[i] = the 20 cells sharing a row, column or 3x3 box with cell i.
PEERS = []
for _i in range(81):
    _r, _c = divmod(_i, 9)
    _br, _bc = _r // 3, _c // 3
    _s = {_r * 9 + _k for _k in range(9) if _k != _c}
    _s |= {_k * 9 + _c for _k in range(9) if _k != _r}
    _s |= {(_br * 3 + _k // 3) * 9 + _bc * 3 + _k % 3
           for _k in range(9) if (_br * 3 + _k // 3, _bc * 3 + _k % 3) != (_r, _c)}
    PEERS.append(tuple(sorted(_s)))

# UNITS[u] = the 9 cells of unit u (rows 0-8, cols 9-17, boxes 18-26).
UNITS = [[_r * 9 + _c for _c in range(9)] for _r in range(9)] + \
        [[_r * 9 + _c for _r in range(9)] for _c in range(9)] + \
        [[(_br * 3 + _r) * 9 + _bc * 3 + _c for _r in range(3) for _c in range(3)]
         for _br in range(3) for _bc in range(3)]


def solve_one(grid):
    """Solve one 81-cell puzzle; return the solved list of digits or None."""
    rows = [FULL] * 9
    cols = [FULL] * 9
    boxes = [FULL] * 9
    cells = [0] * 81
    journal = []  # flat undo log of (kind, idx, prev_value)

    def undo(mark):
        for kind, idx, prev in reversed(journal[mark:]):
            if kind == 0:
                cells[idx] = prev
            elif kind == 1:
                rows[idx] = prev
            elif kind == 2:
                cols[idx] = prev
            else:
                boxes[idx] = prev
        del journal[mark:]

    def assign(i, b):
        """Place digit-bit b at cell i and propagate every forced move."""
        mark = len(journal)
        stack = [(i, b)]
        while stack:
            j, bj = stack.pop()
            rj, cj, bxj = RROW[j], RCOL[j], RBOX[j]
            if cells[j]:
                # Re-assigning the same digit is a no-op; anything else is a
                # conflict.  cells holds the digit (1..9), b is a bit (1<<d-1).
                if cells[j] == bj.bit_length():
                    continue
                undo(mark)
                return False
            if not (rows[rj] & bj and cols[cj] & bj and boxes[bxj] & bj):
                undo(mark)
                return False
            journal.append((0, j, 0))
            journal.append((1, rj, rows[rj]))
            journal.append((2, cj, cols[cj]))
            journal.append((3, bxj, boxes[bxj]))
            cells[j] = bj.bit_length()
            rows[rj] &= ~bj
            cols[cj] &= ~bj
            boxes[bxj] &= ~bj
            # Naked singles among the peers this placement just constrained.
            for k in PEERS[j]:
                if cells[k]:
                    continue
                cand = rows[RROW[k]] & cols[RCOL[k]] & boxes[RBOX[k]]
                if not cand:
                    undo(mark)
                    return False
                if cand & (cand - 1) == 0:
                    stack.append((k, cand))
            # Hidden singles in the three units this placement touched.
            for u in (rj, 9 + cj, 18 + bxj):
                once = 0
                twice = 0
                for m in UNITS[u]:
                    if not cells[m]:
                        cand = rows[RROW[m]] & cols[RCOL[m]] & boxes[RBOX[m]]
                        twice |= once & cand
                        once |= cand
                rest = once & ~twice
                if not rest:
                    continue
                for m in UNITS[u]:
                    if cells[m]:
                        continue
                    h = rows[RROW[m]] & cols[RCOL[m]] & boxes[RBOX[m]] & rest
                    if h and h & (h - 1) == 0:
                        stack.append((m, h))
        return True

    def search():
        """MRV depth-first backtracking over the remaining blank cells."""
        best = -1
        best_cand = 0
        best_n = 10
        for i in range(81):
            if cells[i]:
                continue
            cand = rows[RROW[i]] & cols[RCOL[i]] & boxes[RBOX[i]]
            n = bin(cand).count("1")
            if n == 0:
                return False
            if n < best_n:
                best_n = n
                best = i
                best_cand = cand
                if n == 1:
                    break
        if best == -1:
            return True  # no blank cell left: solved
        cand = best_cand
        while cand:
            b = cand & -cand
            cand -= b
            mark = len(journal)
            if assign(best, b) and search():
                return True
            undo(mark)  # roll back this candidate and all of its propagation
        return False

    for i in range(81):
        d = grid[i]
        if d and not assign(i, 1 << (d - 1)):
            return None
    return cells if search() else None


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    name = os.environ.get("MAKEFUN_CASE_ID") or ""
    inp = os.path.join(in_dir, name + ".in") if name else None
    if not (inp and os.path.exists(inp)):
        files = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
        inp = os.path.join(in_dir, files[0])
        if not name:
            name = os.path.basename(inp)[:-3]

    with open(inp, "r", encoding="utf-8") as fh:
        tokens = fh.read().split()
    n = int(tokens[0])

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name + ".out"), "w", encoding="utf-8") as fh:
        for g in tokens[1:1 + n]:
            solved = solve_one([int(ch) for ch in g])
            if solved is None:
                sys.exit("unsolvable grid")
            fh.write("".join(map(str, solved)))
            fh.write("\n")


if __name__ == "__main__":
    main()
