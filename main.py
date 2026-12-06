#!/usr/bin/env python3
"""The 64-Grid Sudoku Sprint solver (make.fun bounty).

Reads the single case file in /input/ (first line N, then N lines of 81
row-major digits, 0 = blank) and writes the N solved grids to
/output/<case-id>.out, one 81-digit line per grid, in input order.

Algorithm: constraint propagation over row/column/box bitmasks -- naked
singles (a cell with one candidate) and hidden singles (a digit with one
place left in a unit) -- then MRV depth-first backtracking. A flat journal
records every mask/cell change so a failed branch is rolled back exactly.
"""
import sys

# PEERS[i] = the 20 cells sharing a row, column or 3x3 box with cell i.
def _peers():
    table = []
    for i in range(81):
        r, c = divmod(i, 9)
        br, bc = r // 3, c // 3
        s = set()
        for k in range(9):
            if k != c:
                s.add(r * 9 + k)
            if k != r:
                s.add(k * 9 + c)
            rr, cc = br * 3 + k // 3, bc * 3 + k % 3
            if (rr, cc) != (r, c):
                s.add(rr * 9 + cc)
        table.append(tuple(sorted(s)))
    return table
PEERS = _peers()
# UNITS[u] = the 9 cells of unit u (rows 0-8, cols 9-17, boxes 18-26).
UNITS = [[r * 9 + c for c in range(9)] for r in range(9)] + \
        [[r * 9 + c for r in range(9)] for c in range(9)] + \
        [[(br * 3 + r) * 9 + bc * 3 + c for r in range(3) for c in range(3)]
         for br in range(3) for bc in range(3)]
FULL = 0x1FF  # candidates 1..9 as bits 0..8
# Precomputed row / col / box index per cell -- avoids divmod in the hot path.
RROW = [i // 9 for i in range(81)]
RCOL = [i % 9 for i in range(81)]
RBOX = [(i // 27) * 3 + (i % 9) // 3 for i in range(81)]


def solve_one(grid):
    """Solve one 81-cell puzzle; return the solved list or None."""
    rows = [FULL] * 9
    cols = [FULL] * 9
    boxes = [FULL] * 9
    cells = [0] * 81
    journal = []  # flat undo log: (kind, idx, prev_value) pairs

    def assign(i, b):
        """Place digit-bit b at cell i and propagate forced moves."""
        nonlocal journal
        mark = len(journal)
        stack = [(i, b)]
        ok = True
        while stack and ok:
            j, bj = stack.pop()
            if cells[j]:
                if cells[j] == bj.bit_length():
                    continue  # already forced to this digit
                ok = False
                break
            rj, cj = RROW[j], RCOL[j]
            bxj = RBOX[j]
            if not (rows[rj] & bj and cols[cj] & bj and boxes[bxj] & bj):
                ok = False
                break
            journal.append((0, j, cells[j]))
            journal.append((1, rj, rows[rj]))
            journal.append((2, cj, cols[cj]))
            journal.append((3, bxj, boxes[bxj]))
            cells[j] = bj.bit_length()
            rows[rj] &= ~bj
            cols[cj] &= ~bj
            boxes[bxj] &= ~bj
            touched = set()
            # Naked singles among the peers we just constrained.
            for k in PEERS[j]:
                if cells[k]:
                    continue
                rk, ck = RROW[k], RCOL[k]
                cand = rows[rk] & cols[ck] & boxes[RBOX[k]]
                if cand == 0:
                    ok = False
                    break
                if cand & (cand - 1) == 0:
                    stack.append((k, cand))
                touched.add(rk)
                touched.add(9 + ck)
                touched.add(18 + RBOX[k])
            if not ok:
                break
            # Hidden singles in units touched by this placement.
            for u in (rj, 9 + cj, 18 + bxj):
                unit = UNITS[u]
                once = 0
                twice = 0
                for m in unit:
                    if cells[m]:
                        continue
                    rm, cm = RROW[m], RCOL[m]
                    cand = rows[rm] & cols[cm] & boxes[RBOX[m]]
                    twice |= once & cand
                    once |= cand
                rest = once & ~twice
                if rest == 0:
                    continue
                for m in unit:
                    if cells[m]:
                        continue
                    rm, cm = RROW[m], RCOL[m]
                    cand = rows[rm] & cols[cm] & boxes[RBOX[m]]
                    h = cand & rest
                    if h and h & (h - 1) == 0:
                        stack.append((m, h))
        if not ok:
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
            return False
        return True

    def search():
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
            return True  # solved
        cand = best_cand
        while cand:
            b = cand & -cand
            cand -= b
            mark = len(journal)
            if assign(best, b) and search():
                return True
            # Roll back to the mark (covers the branch cell plus all of
            # assign's propagation) and try the next candidate digit.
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
        return False

    for i in range(81):
        d = grid[i]
        if d:
            if not assign(i, 1 << (d - 1)):
                return None
    if not search():
        return None
    return cells


def main():
    import os
    inp = None
    d = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    name = os.environ.get("MAKEFUN_CASE_ID")
    if name:
        inp = os.path.join(d, name + ".in")
    if not (inp and os.path.exists(inp)):
        try:
            files = sorted(f for f in os.listdir(d) if f.endswith(".in"))
            inp = os.path.join(d, files[0]) if files else None
        except OSError:
            inp = None
    if inp is None:
        sys.exit("no input file found in /input")
    with open(inp, "r", encoding="utf-8") as fh:
        data = fh.read()

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if name is None:
        name = os.path.basename(inp)[:-3]
    out = os.path.join(out_dir, name + ".out")

    lines = data.split()
    if not lines:
        sys.exit("empty input")
    n = int(lines[0])
    grids = lines[1:1 + n]

    res = []
    for g in grids:
        grid = [int(ch) for ch in g]
        solved = solve_one(grid)
        if solved is None:
            sys.exit("unsolvable grid")
        res.append("".join(map(str, solved)))

    os.makedirs(out_dir, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(res))
        fh.write("\n")


if __name__ == "__main__":
    main()
