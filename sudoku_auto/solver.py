"""Sudoku solver using Knuth's Algorithm X (exact cover), like the Lisp version.

Supports irregular boxes: ``regions`` is a 9x9 grid of region ids (0-8).
"""

from __future__ import annotations

from typing import Iterator, List, Optional, Sequence

Grid = List[List[int]]

STANDARD_REGIONS: Grid = [[(r // 3) * 3 + c // 3 for c in range(9)] for r in range(9)]


def _algorithm_x(X: dict, Y: dict, solution: list) -> Iterator[list]:
    if not X:
        yield list(solution)
        return
    c = min(X, key=lambda col: len(X[col]))
    for r in list(X[c]):
        solution.append(r)
        cols = _select(X, Y, r)
        yield from _algorithm_x(X, Y, solution)
        _deselect(X, Y, r, cols)
        solution.pop()


def _select(X, Y, r):
    cols = []
    for j in Y[r]:
        for i in X[j]:
            for k in Y[i]:
                if k != j:
                    X[k].remove(i)
        cols.append(X.pop(j))
    return cols


def _deselect(X, Y, r, cols):
    for j in reversed(Y[r]):
        X[j] = cols.pop()
        for i in X[j]:
            for k in Y[i]:
                if k != j:
                    X[k].add(i)


def validate_regions(regions: Sequence[Sequence[int]]) -> bool:
    """True if there are 9 regions of exactly 9 orthogonally connected cells."""
    cells = {}
    for r in range(9):
        for c in range(9):
            cells.setdefault(regions[r][c], []).append((r, c))
    if len(cells) != 9 or any(len(v) != 9 for v in cells.values()):
        return False
    for rid, members in cells.items():
        seen, stack = {members[0]}, [members[0]]
        while stack:
            r, c = stack.pop()
            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= nr < 9 and 0 <= nc < 9 and (nr, nc) not in seen and regions[nr][nc] == rid:
                    seen.add((nr, nc))
                    stack.append((nr, nc))
        if len(seen) != 9:
            return False
    return True


def find_conflicts(grid: Sequence[Sequence[int]], regions=STANDARD_REGIONS) -> List[tuple]:
    """Return cells (r, c) whose digit is duplicated in a row, column or box."""
    bad = set()
    for r in range(9):
        for c in range(9):
            d = grid[r][c]
            if not d:
                continue
            for r2 in range(9):
                for c2 in range(9):
                    if (r2, c2) != (r, c) and grid[r2][c2] == d and (
                        r2 == r or c2 == c or regions[r2][c2] == regions[r][c]
                    ):
                        bad.add((r, c))
    return sorted(bad)


def solve_all(grid: Sequence[Sequence[int]], regions=STANDARD_REGIONS) -> Iterator[Grid]:
    regions = [list(row) for row in regions]
    if not validate_regions(regions):
        raise ValueError("invalid regions: need 9 connected regions of 9 cells")
    X = {}
    for kind in ("cell", "row", "col", "box"):
        for a in range(9):
            for b in range(9 if kind == "cell" else 10):
                if kind != "cell" and b == 0:
                    continue
                X[(kind, a, b)] = set()
    Y = {}
    for r in range(9):
        for c in range(9):
            for d in range(1, 10):
                Y[(r, c, d)] = [("cell", r, c), ("row", r, d), ("col", c, d), ("box", regions[r][c], d)]
    for key, cols in Y.items():
        for col in cols:
            X[col].add(key)
    for r in range(9):
        for c in range(9):
            d = grid[r][c]
            if d:
                if (r, c, d) not in X[("cell", r, c)]:
                    return  # conflicts with an earlier given
                _select(X, Y, (r, c, d))
    for sol in _algorithm_x(X, Y, []):
        out = [list(row) for row in grid]
        for r, c, d in sol:
            out[r][c] = d
        yield out


def solve(grid, regions=STANDARD_REGIONS) -> Optional[Grid]:
    return next(solve_all(grid, regions), None)


def count_solutions(grid, regions=STANDARD_REGIONS, limit: int = 2) -> int:
    n = 0
    for _ in solve_all(grid, regions):
        n += 1
        if n >= limit:
            break
    return n


def format_grid(grid, regions=None) -> str:
    lines = []
    for r in range(9):
        lines.append(" ".join(str(d) if d else "." for d in grid[r]))
    if regions is not None and [list(x) for x in regions] != STANDARD_REGIONS:
        lines.append("")
        for r in range(9):
            lines.append("".join("ABCDEFGHI"[x] for x in regions[r]))
    return "\n".join(lines)


def parse_grid_text(text: str):
    """Parse the format written by ``format_grid`` (digits, '.' or '0' for empty;
    optional 9 lines of letters A-I describing irregular boxes)."""
    rows, region_rows = [], []
    for line in text.splitlines():
        s = line.replace(" ", "").strip()
        if not s or s.startswith("#"):
            continue
        if len(s) == 9 and all(ch in "123456789.0" for ch in s) and len(rows) < 9:
            rows.append([0 if ch in ".0" else int(ch) for ch in s])
        elif len(s) == 9 and all(ch.upper() in "ABCDEFGHI" for ch in s):
            region_rows.append(["ABCDEFGHI".index(ch.upper()) for ch in s])
        else:
            raise ValueError(f"cannot parse line: {line!r}")
    if len(rows) != 9:
        raise ValueError("need 9 rows of digits")
    regions = region_rows if len(region_rows) == 9 else STANDARD_REGIONS
    return rows, regions
