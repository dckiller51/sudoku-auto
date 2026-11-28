"""Read a Sudoku grid from an image: locate the grid, find the boxes (regular or
irregular), and recognise the digits.

Digit recognition needs no external OCR engine: a small k-nearest-neighbours
model is trained on the fly from digits rendered with fonts installed on the
machine (Segoe UI on Windows, which is what Microsoft Sudoku uses). If
Tesseract is installed it can be used instead with ``ocr="tesseract"``.
"""

from __future__ import annotations

import glob
import os
from dataclasses import dataclass, field
from functools import lru_cache
from typing import List, Optional

import cv2
import numpy as np

from .solver import STANDARD_REGIONS, find_conflicts, solve, validate_regions

CELL = 64          # size of one cell in the rectified grid image
SIDE = CELL * 9
FEAT = 32          # digit glyphs are normalised to FEAT x FEAT


@dataclass
class GridReading:
    digits: List[List[int]]
    regions: List[List[int]]
    corners: np.ndarray                # 4x2 float32, TL TR BR BL in source image px
    warped: np.ndarray                 # rectified grid image (BGR, SIDE x SIDE)
    confidence: List[List[float]] = field(default_factory=list)
    region_method: str = "standard"
    ice: set = field(default_factory=set)          # cells covered by ice (Ice Breaker)
    pad: Optional[list] = None                     # centres of the 1-9 buttons, image px
    digit_method: str = "font"
    pad_selected: Optional[int] = None             # digit button left selected in the game

    def cell_center(self, r: int, c: int) -> tuple:
        """Centre of cell (r, c) in source-image coordinates."""
        M = cv2.getPerspectiveTransform(
            np.float32([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]]), self.corners
        )
        pt = np.float32([[[(c + 0.5) * CELL, (r + 0.5) * CELL]]])
        x, y = cv2.perspectiveTransform(pt, M)[0, 0]
        return float(x), float(y)


# --------------------------------------------------------------------------
# Grid location
# --------------------------------------------------------------------------

def _order_corners(pts: np.ndarray) -> np.ndarray:
    pts = pts.reshape(4, 2).astype(np.float32)
    s, d = pts.sum(1), np.diff(pts, axis=1).ravel()
    return np.float32([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]])


def find_grid_candidates(img: np.ndarray, min_frac: float = 0.02) -> List[np.ndarray]:
    """Return square-ish quadrilaterals that may be Sudoku grids, largest first."""
    pad = 12  # so grids touching the image edge still form closed contours
    gray = cv2.copyMakeBorder(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), pad, pad, pad, pad,
                              cv2.BORDER_REPLICATE)
    h, w = gray.shape
    min_area = min_frac * h * w
    cands = []
    edge_maps = [
        cv2.adaptiveThreshold(cv2.GaussianBlur(gray, (5, 5), 0), 255,
                              cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2),
        cv2.dilate(cv2.Canny(gray, 30, 90), np.ones((3, 3), np.uint8)),
    ]
    for bw in edge_maps:
        contours, _ = cv2.findContours(bw, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area:
                continue
            approx = cv2.approxPolyDP(cnt, 0.02 * cv2.arcLength(cnt, True), True)
            if len(approx) != 4 or not cv2.isContourConvex(approx):
                continue
            x, y, bw_, bh = cv2.boundingRect(approx)
            if not 0.8 < bw_ / bh < 1.25:
                continue
            q = np.clip(_order_corners(approx) - pad, 0, [img.shape[1] - 1, img.shape[0] - 1])
            cands.append((area, q.astype(np.float32)))
    # Second strategy, robust for screenshots where the grid touches other
    # widgets: the horizontal lines of a grid all share the same left and right
    # ends, and together they span a square.
    bw = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 15, 8)
    L = max(10, min(h, w) // 25)
    hl = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (L, 1)))
    n, _, st, _ = cv2.connectedComponentsWithStats(hl, 8)
    segs = [tuple(int(v) for v in st[i][:4]) for i in range(1, n) if st[i][2] >= 4 * L]
    used = set()
    for i, (x0, y0, sw, sh) in enumerate(segs):
        if i in used:
            continue
        tol = max(6, sw // 40)
        group = [j for j, (x, y, ww, hh) in enumerate(segs)
                 if abs(x - x0) <= tol and abs(x + ww - x0 - sw) <= tol]
        if len(group) < 6:
            continue
        used.update(group)
        xl = int(np.median([segs[j][0] for j in group]))
        xr = int(np.median([segs[j][0] + segs[j][2] for j in group]))
        yt = min(segs[j][1] for j in group)
        yb = max(segs[j][1] + segs[j][3] for j in group)
        width = xr - xl
        if abs((yb - yt) - width) > 0.12 * width:
            continue
        q = np.float32([[xl, yt], [xr, yt], [xr, yb], [xl, yb]]) - pad
        q = np.clip(q, 0, [img.shape[1] - 1, img.shape[0] - 1]).astype(np.float32)
        cands.append((width * (yb - yt) * 1.01, q))
    cands.sort(key=lambda t: -t[0])
    # drop near duplicates
    out: List[np.ndarray] = []
    for _, q in cands:
        if all(np.abs(q - o).max() > 8 for o in out):
            out.append(q)
    return out


def _grid_score(warped: np.ndarray) -> float:
    """How much the rectified image looks like a 9x9 grid: every one of the 8
    inner lines in both directions must stand out from the cell interiors."""
    gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY).astype(np.float32)
    scores = []
    for prof in (np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0)).mean(0),
                 np.abs(cv2.Sobel(gray, cv2.CV_32F, 0, 1)).mean(1)):
        on = np.array([prof[i * CELL - 4:i * CELL + 5].max() for i in range(1, 9)])
        off = np.median([prof[i * CELL + 8:i * CELL + 16].mean() for i in range(9)] +
                        [prof[(i + 1) * CELL - 16:(i + 1) * CELL - 8].mean() for i in range(9)])
        scores.append(np.sort(on)[1] / (off + 1.0))   # 2nd weakest line, tolerate one
    return float(min(scores))


def warp(img: np.ndarray, corners: np.ndarray) -> np.ndarray:
    M = cv2.getPerspectiveTransform(corners, np.float32([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]]))
    return cv2.warpPerspective(img, M, (SIDE, SIDE), flags=cv2.INTER_AREA)


def locate_grid(img: np.ndarray, index: int = 0):
    """Pick the grid: the largest candidate that looks like a 9x9 grid.
    ``index`` selects among several grids (e.g. 1 = second largest)."""
    good = []
    for q in find_grid_candidates(img):
        w = warp(img, q)
        if _grid_score(w) > 1.2:
            if all(not _inside(q, g) for g, _ in good):   # skip boxes inside a grid
                good.append((q, w))
    if good:
        big = max(cv2.contourArea(g.reshape(-1, 1, 2)) for g, _ in good)
        good = [t for t in good if cv2.contourArea(t[0].reshape(-1, 1, 2)) > 0.1 * big]
        good.sort(key=lambda t: (round(t[0][:, 1].mean() / 50), t[0][:, 0].mean()))
    if not good:
        raise RuntimeError("no Sudoku grid found in the image")
    if index >= len(good):
        raise RuntimeError(f"only {len(good)} grid(s) found")
    return good[index]


def _inside(q: np.ndarray, outer: np.ndarray) -> bool:
    poly = outer.reshape(-1, 1, 2)
    c = q.mean(0)
    return cv2.pointPolygonTest(poly, (float(c[0]), float(c[1])), False) >= 0


# --------------------------------------------------------------------------
# Regions (boxes)
# --------------------------------------------------------------------------

class _UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def _regions_from_links(links) -> Optional[List[List[int]]]:
    uf = _UF(81)
    for (a, b) in links:
        uf.union(a, b)
    ids, regions = {}, [[0] * 9 for _ in range(9)]
    for i in range(81):
        root = uf.find(i)
        ids.setdefault(root, len(ids))
        regions[i // 9][i % 9] = ids[root]
    if len(ids) == 9 and validate_regions(regions):
        return _canonical(regions)
    return None


def _canonical(regions):
    order = {}
    for r in range(9):
        for c in range(9):
            order.setdefault(regions[r][c], len(order))
    return [[order[x] for x in row] for row in regions]


def _edges():
    for r in range(9):
        for c in range(9):
            if c < 8:
                yield ("v", r, c)   # border between (r,c) and (r,c+1)
            if r < 8:
                yield ("h", r, c)   # border between (r,c) and (r+1,c)


def _edge_cells(e):
    k, r, c = e
    return (r * 9 + c, r * 9 + c + 1) if k == "v" else (r * 9 + c, (r + 1) * 9 + c)


def _border_strength(gray: np.ndarray, e) -> float:
    """Integrated darkness of the line separating two cells."""
    k, r, c = e
    m = CELL // 4
    if k == "v":
        x = (c + 1) * CELL
        strip = gray[r * CELL + m:(r + 1) * CELL - m, x - CELL // 8:x + CELL // 8]
        prof = strip.mean(0)
    else:
        y = (r + 1) * CELL
        strip = gray[y - CELL // 8:y + CELL // 8, c * CELL + m:(c + 1) * CELL - m]
        prof = strip.mean(1)
    # A border is a line darker (or lighter, on dark themes) than BOTH cells
    # it separates. Comparing with each side separately ignores a change of
    # background (cells highlighted in grey by the game, selected row/box).
    left, right = float(np.median(prof[:3])), float(np.median(prof[-3:]))
    dark = np.clip(min(left, right) - prof - 6, 0, None).sum()
    light = np.clip(prof - max(left, right) - 6, 0, None).sum()
    return float(max(dark, light))


def regions_by_borders(warped: np.ndarray) -> Optional[List[List[int]]]:
    gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY).astype(np.float32)
    edges = list(_edges())
    s = np.array([_border_strength(gray, e) for e in edges])
    order = np.sort(s)
    # try every split between "thin" and "thick" lines, largest gaps first
    gaps = np.argsort(-np.diff(order))[:6]
    for gi in gaps:
        thr = (order[gi] + order[gi + 1]) / 2
        if order[gi + 1] < 1.3 * order[gi] + 2:
            continue
        links = [_edge_cells(e) for e, v in zip(edges, s) if v < thr]
        reg = _regions_from_links(links)
        if reg:
            return reg
    return None


def _cell_background(warped_lab, r, c):
    m = CELL // 8
    cell = warped_lab[r * CELL + m:(r + 1) * CELL - m, c * CELL + m:(c + 1) * CELL - m].reshape(-1, 3)
    # the background is the most common colour; digits are a minority
    return np.median(cell, axis=0)


def regions_by_color(warped: np.ndarray) -> Optional[List[List[int]]]:
    lab = cv2.cvtColor(warped, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg = np.array([[_cell_background(lab, r, c) for c in range(9)] for r in range(9)])
    edges = list(_edges())
    dist = []
    for e in edges:
        a, b = _edge_cells(e)
        dist.append(np.linalg.norm(bg[a // 9, a % 9] - bg[b // 9, b % 9]))
    dist = np.array(dist)
    for thr in sorted(set(np.round(np.concatenate([[3, 5, 8, 12, 16, 20, 25, 30], dist]), 1))):
        reg = _regions_from_links([_edge_cells(e) for e, d in zip(edges, dist) if d <= thr])
        if reg:
            return reg
    return None


def detect_regions(warped: np.ndarray):
    reg = regions_by_borders(warped)
    if reg:
        return reg, "borders"
    reg = regions_by_color(warped)
    if reg:
        return reg, "colors"
    return [row[:] for row in STANDARD_REGIONS], "standard (fallback)"


# --------------------------------------------------------------------------
# Digits
# --------------------------------------------------------------------------

_FONT_PATTERNS = [
    # Windows (Microsoft Sudoku uses Segoe UI)
    r"C:\Windows\Fonts\segoeui*.ttf", r"C:\Windows\Fonts\arial*.ttf",
    r"C:\Windows\Fonts\calibri*.ttf", r"C:\Windows\Fonts\tahoma*.ttf",
    r"C:\Windows\Fonts\verdana*.ttf", r"C:\Windows\Fonts\bahnschrift.ttf",
    # macOS
    "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial*.ttf",
    "/System/Library/Fonts/Supplemental/Arial*.ttf", "/System/Library/Fonts/SFNS*.ttf",
    # Linux
    "/usr/share/fonts/**/DejaVuSans*.ttf", "/usr/share/fonts/**/Liberation*Sans*.ttf",
    "/usr/share/fonts/**/Noto*Sans-*.ttf", "/usr/share/fonts/**/Ubuntu-*.ttf",
]


def _font_files():
    files = []
    for pat in _FONT_PATTERNS:
        files += glob.glob(pat, recursive=True)
    extra = os.environ.get("SUDOKU_FONTS")
    if extra:
        files += extra.split(os.pathsep)
    files = [f for f in files if "Mono" not in f and "Symbol" not in f and "emoji" not in f.lower()]
    return sorted(set(files))[:40]


def _normalise(mask: np.ndarray) -> Optional[np.ndarray]:
    """Crop a binary glyph to its bounding box and fit it in FEAT x FEAT."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    g = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = g.shape
    s = (FEAT - 4) / max(h, w)
    g = cv2.resize(g, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)
    out = np.zeros((FEAT, FEAT), np.float32)
    y0, x0 = (FEAT - g.shape[0]) // 2, (FEAT - g.shape[1]) // 2
    out[y0:y0 + g.shape[0], x0:x0 + g.shape[1]] = g
    return out


def _hog(img: np.ndarray, cell: int = 8, bins: int = 9) -> np.ndarray:
    """Histogram of oriented gradients (plain numpy: OpenCV 5 dropped HOGDescriptor)."""
    g = img.astype(np.float32)
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]
    gy[1:-1, :] = g[2:, :] - g[:-2, :]
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) % 180.0) / (180.0 / bins)
    b0 = np.floor(ang).astype(int) % bins
    w1 = ang - np.floor(ang)
    n = img.shape[0] // cell
    hist = np.zeros((n, n, bins), np.float32)
    for i in range(n):
        for j in range(n):
            sl = (slice(i * cell, (i + 1) * cell), slice(j * cell, (j + 1) * cell))
            m, b, w = mag[sl].ravel(), b0[sl].ravel(), w1[sl].ravel()
            np.add.at(hist[i, j], b, m * (1 - w))
            np.add.at(hist[i, j], (b + 1) % bins, m * w)
    blocks = []
    for i in range(n - 1):                      # 2x2-cell blocks, L2-Hys normalised
        for j in range(n - 1):
            v = hist[i:i + 2, j:j + 2].ravel()
            v = v / (np.linalg.norm(v) + 1e-6)
            v = np.minimum(v, 0.2)
            blocks.append(v / (np.linalg.norm(v) + 1e-6))
    return np.concatenate(blocks)


def _features(glyph: np.ndarray, aspect: float) -> np.ndarray:
    img = (glyph * 255 / max(glyph.max(), 1e-6)).astype(np.uint8)
    hog = _hog(img)
    small = cv2.resize(glyph, (8, 8), interpolation=cv2.INTER_AREA).ravel() / max(glyph.max(), 1e-6)
    return np.concatenate([hog, small * 0.5, [aspect * 2.0]]).astype(np.float32)


class _KNN:
    """k-nearest neighbours in numpy (OpenCV 5 dropped cv2.ml)."""

    def __init__(self, X, y):
        self.X, self.y = X.astype(np.float32), y.astype(int)
        self.sq = (self.X ** 2).sum(1)

    def vote(self, f, k=5):
        d = self.sq - 2 * self.X @ f + (f ** 2).sum()
        idx = np.argpartition(d, k)[:k]
        votes = self.y[idx]
        vals, counts = np.unique(votes, return_counts=True)
        best = vals[np.argmax(counts)]
        return int(best), float((votes == best).mean())


@lru_cache(maxsize=1)
def _knn():
    from PIL import Image, ImageDraw, ImageFont

    fonts = _font_files()
    if not fonts:
        raise RuntimeError("no font found to train the digit recogniser; set SUDOKU_FONTS")
    X, y = [], []
    for f in fonts:
        for size in (40, 56):
            try:
                font = ImageFont.truetype(f, size)
            except OSError:
                continue
            for d in range(1, 10):
                im = Image.new("L", (size * 2, size * 2), 0)
                ImageDraw.Draw(im).text((size // 2, size // 4), str(d), fill=255, font=font)
                a = np.asarray(im, np.float32) / 255
                for k in (0, 1, -1):  # bolder / thinner variants
                    b = a if k == 0 else (cv2.dilate(a, np.ones((2, 2))) if k > 0 else cv2.erode(a, np.ones((2, 2))))
                    b = (b > 0.5).astype(np.float32)
                    ys, xs = np.nonzero(b)
                    if len(xs) == 0:
                        continue
                    aspect = (xs.max() - xs.min() + 1) / (ys.max() - ys.min() + 1)
                    g = _normalise(b)
                    X.append(_features(g, aspect))
                    y.append(d)
    return _KNN(np.array(X), np.array(y))


def extract_glyph(cell_bgr: np.ndarray):
    """Return (binary glyph mask, aspect) of the main digit in a cell, or None.
    Pencil marks (small digits) are ignored."""
    h, w = cell_bgr.shape[:2]
    m = int(h * 0.1)
    inner = cell_bgr[m:h - m, m:w - m]
    lab = cv2.cvtColor(inner, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg = np.median(lab.reshape(-1, 3), axis=0)
    diff = np.linalg.norm(lab - bg, axis=2)
    if diff.max() < 40:
        return None
    ih0, iw0 = diff.shape
    centre = diff[ih0 // 5:ih0 - ih0 // 5, iw0 // 5:iw0 - iw0 // 5]
    peak = float(np.percentile(centre, 99))      # ignore stray grid-line pixels at the edges
    if peak < 40:
        return None
    thr = max(35.0, peak * 0.45)
    mask = (diff > thr).astype(np.uint8)
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    ih, iw = mask.shape
    keep = np.zeros_like(mask)
    for i in range(1, n):
        x, y, cw, ch, area = stats[i]
        if ch < 0.38 * h or area < 0.01 * ih * iw:
            continue  # pencil marks, specks
        if x == 0 and cw > 0.8 * iw or y == 0 and ch > 0.95 * ih:
            continue  # leftover grid line / selection border
        keep[lbl == i] = 1
    if keep.sum() == 0:
        return None
    ys, xs = np.nonzero(keep)
    aspect = (xs.max() - xs.min() + 1) / (ys.max() - ys.min() + 1)
    return keep.astype(np.float32), aspect


def recognise_digits(warped: np.ndarray, ocr: str = "knn"):
    digits = [[0] * 9 for _ in range(9)]
    conf = [[1.0] * 9 for _ in range(9)]
    knn = _knn() if ocr == "knn" else None
    for r in range(9):
        for c in range(9):
            cell = warped[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
            g = extract_glyph(cell)
            if g is None:
                continue
            mask, aspect = g
            if ocr == "tesseract":
                digits[r][c], conf[r][c] = _tesseract(mask)
                continue
            feat = _features(_normalise(mask), aspect)
            digits[r][c], conf[r][c] = knn.vote(feat, 5)
    return digits, conf


def _tesseract(mask):
    import pytesseract

    img = (255 - cv2.copyMakeBorder((mask * 255).astype(np.uint8), 20, 20, 20, 20,
                                    cv2.BORDER_CONSTANT, value=0))
    txt = pytesseract.image_to_string(img, config="--psm 10 -c tessedit_char_whitelist=123456789").strip()
    return (int(txt[0]), 0.9) if txt[:1].isdigit() else (0, 0.0)


# --------------------------------------------------------------------------

def find_number_pad(img: np.ndarray, reading: GridReading):
    """Locate the 1-9 buttons that Microsoft Sudoku draws under the grid.

    Returns a list of 9 (x, y) centres in image coordinates, or None.
    Keyboard digits are ignored by the game, so the pad must be clicked."""
    xs = reading.corners[:, 0]
    left, right = float(xs.min()), float(xs.max())
    bottom = float(reading.corners[:, 1].max())
    cell = (right - left) / 9
    y0, y1 = int(bottom + 2), int(min(img.shape[0], bottom + 2.5 * cell))
    x0, x1 = int(max(0, left - cell / 2)), int(min(img.shape[1], right + cell / 2))
    if y1 - y0 < cell / 2:
        return None
    hsv = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    # saturated, not-too-dark buttons (blue in the default theme, any hue works)
    mask = ((hsv[:, :, 1] > 90) & (hsv[:, :, 2] > 60)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, _, st, cen = cv2.connectedComponentsWithStats(mask, 8)
    boxes = [st[i] for i in range(1, n)
             if 0.5 * cell < st[i][2] < 1.3 * cell and 0.5 * cell < st[i][3] < 2 * cell]
    # a charm drawn on a button can form its own blob inside the button: drop it
    def inside(a, b):
        return (a is not b and b[0] <= a[0] and b[1] <= a[1] and a[0] + a[2] <= b[0] + b[2]
                and a[1] + a[3] <= b[1] + b[3])
    boxes = [a for a in boxes if not any(inside(a, b) for b in boxes)]
    if len(boxes) != 9:
        return None
    blobs = sorted((b[0] + b[2] / 2 + x0, b[1] + b[3] / 2 + y0) for b in boxes)
    ys = [y for _, y in blobs]
    if max(ys) - min(ys) > cell / 2:
        return None              # not one row of buttons
    return [(float(x), float(y)) for x, y in blobs]


def render_solution(reading: GridReading, solution, img: Optional[np.ndarray] = None) -> np.ndarray:
    """Draw the missing digits on the rectified grid (or on the source image)."""
    if img is None:
        out = reading.warped.copy()
        pos = lambda r, c: ((c + 0.5) * CELL, (r + 0.5) * CELL)
        scale = CELL / 64
    else:
        out = img.copy()
        pos = reading.cell_center
        side = np.linalg.norm(reading.corners[1] - reading.corners[0])
        scale = side / 9 / 64
    for r in range(9):
        for c in range(9):
            if reading.digits[r][c] or not solution[r][c]:
                continue
            x, y = pos(r, c)
            txt = str(solution[r][c])
            (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, 1.3 * scale, max(1, int(3 * scale)))
            cv2.putText(out, txt, (int(x - tw / 2), int(y + th / 2)), cv2.FONT_HERSHEY_SIMPLEX,
                        1.3 * scale, (200, 90, 20), max(1, int(3 * scale)), cv2.LINE_AA)
    return out


# --------------------------------------------------------------------------
# Glyphs from the game's own number pad (works for any theme, incl. Symbols)
# --------------------------------------------------------------------------

def extract_shape(cell_bgr: np.ndarray, min_height: float = 0.38, in_grid: bool = False, bg=None):
    """Silhouette of the symbol in a cell or on a pad button: background taken
    from the border ring, holes filled, so a coloured charm on the grid and the
    same charm on a blue button give the same shape. Returns (mask, aspect)."""
    h, w = cell_bgr.shape[:2]
    m = int(h * 0.1)
    inner = cv2.cvtColor(cell_bgr[m:h - m, m:w - m], cv2.COLOR_BGR2LAB).astype(np.float32)
    ih, iw = inner.shape[:2]
    b = max(2, ih // 16)
    ring = np.concatenate([inner[:b].reshape(-1, 3), inner[-b:].reshape(-1, 3),
                           inner[:, :b].reshape(-1, 3), inner[:, -b:].reshape(-1, 3)])
    diff = np.linalg.norm(inner - (np.median(ring, axis=0) if bg is None else bg), axis=2)
    centre = diff[ih // 5:ih - ih // 5, iw // 5:iw - iw // 5]
    peak = float(np.percentile(centre, 99))
    if peak < 40:
        return None
    mask = (diff > max(30.0, peak * 0.35)).astype(np.uint8)
    if in_grid:                    # erase grid lines crossing the edge bands of the crop
        band = max(2, ih // 6)
        rows, cols = mask.mean(axis=1) > 0.7, mask.mean(axis=0) > 0.7
        rows[band:ih - band] = False
        cols[band:iw - band] = False
        mask[rows, :] = 0
        mask[:, cols] = 0
    k = max(3, ih // 12)
    grouped = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    n, lbl, st, _ = cv2.connectedComponentsWithStats(grouped, 8)
    best = None
    for i in range(1, n):
        x, y, cw, ch, area = st[i]
        if ch < min_height * h:
            continue
        if (cw > 0.8 * iw and ch < 0.25 * ih) or (ch > 0.8 * ih and cw < 0.25 * iw):
            continue  # a stray grid line, not a symbol
        if best is None or area > st[best][4]:
            best = i
    if best is None:
        return None
    blob = (lbl == best).astype(np.uint8)
    cnts, _ = cv2.findContours(blob, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(blob)
    cv2.drawContours(filled, cnts, -1, 1, thickness=-1)
    ys, xs = np.nonzero(filled)
    touches = (xs.min() <= 1) + (ys.min() <= 1) + (xs.max() >= iw - 2) + (ys.max() >= ih - 2)
    bw_, bh_ = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    if in_grid and (touches >= 2 or (bw_ > 0.7 * iw and bh_ > 0.7 * ih and len(xs) > 0.85 * bw_ * bh_)):
        return None   # region-border glow (or the cell inside it), not a symbol
    if abs(xs.mean() - iw / 2) > 0.2 * iw or abs(ys.mean() - ih / 2) > 0.2 * ih:
        return None   # off-centre: a coloured region border glow, not a symbol
    aspect = (xs.max() - xs.min() + 1) / (ys.max() - ys.min() + 1)
    return filled.astype(np.float32), aspect, _body_colour(inner, filled)


def _body_colour(lab, filled):
    """Median a*, b* of the most saturated half of the symbol (its body colour,
    not a white outline or the background showing through)."""
    pix = lab[filled > 0]
    chroma = np.hypot(pix[:, 1] - 128, pix[:, 2] - 128)
    top = pix[chroma >= np.median(chroma)]
    return np.array([np.median(top[:, 1]) - 128, np.median(top[:, 2]) - 128], np.float32)


def _shape_features(mask, aspect, colour=None):
    g = _normalise(mask)
    small = cv2.resize(g, (12, 12), interpolation=cv2.INTER_AREA).ravel()
    return np.concatenate([small / max(small.max(), 1e-6), [aspect * 2.0]]).astype(np.float32)


def pad_templates(img: np.ndarray, reading: GridReading, pad):
    """Shape of the symbol drawn on each of the 9 pad buttons."""
    side = float(np.linalg.norm(reading.corners[1] - reading.corners[0])) / 9
    feats, colours = [], []
    for x, y in pad:
        h = int(side * 0.95)
        x0, y0 = int(x - h / 2), int(y - h / 2)
        crop = img[max(0, y0):y0 + h, max(0, x0):x0 + h]
        if crop.size == 0:
            return None
        crop = cv2.resize(crop, (CELL, CELL), interpolation=cv2.INTER_CUBIC)
        g = extract_shape(crop)
        if g is None:
            return None
        feats.append(_shape_features(*g))
        colours.append(g[2])
    return np.array(feats), np.array(colours)


def grid_background(warped: np.ndarray):
    lab = cv2.cvtColor(warped, cv2.COLOR_BGR2LAB).astype(np.float32)
    q = CELL * 3 // 10
    centres = [lab[r * CELL + q:(r + 1) * CELL - q, c * CELL + q:(c + 1) * CELL - q]
               for r in range(9) for c in range(9)]
    return np.median(np.concatenate([x.reshape(-1, 3) for x in centres]), axis=0), centres


def cell_background(warped: np.ndarray, r: int, c: int, fallback):
    """Background of one cell (white, or the grey/yellow the game paints on
    highlighted cells): median of the light pixels of the cell's edge band."""
    lab = cv2.cvtColor(warped[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL],
                       cv2.COLOR_BGR2LAB).astype(np.float32)
    m, b = CELL // 10, CELL // 6
    inner = lab[m:CELL - m, m:CELL - m]
    ring = np.concatenate([inner[:b].reshape(-1, 3), inner[-b:].reshape(-1, 3),
                           inner[:, :b].reshape(-1, 3), inner[:, -b:].reshape(-1, 3)])
    light = ring[ring[:, 0] > 150]                 # drop grid lines and dark strokes
    if len(light) < 0.3 * len(ring):
        return fallback
    return np.median(light, axis=0)


def selected_cell(warped: np.ndarray):
    """The cell the game shows as selected (the most yellow one), or None when
    no cell stands out (no selection, or a theme that marks it differently)."""
    gbg, _ = grid_background(warped)
    bgs = {(r, c): cell_background(warped, r, c, gbg) for r in range(9) for c in range(9)}
    # A clearly yellow cell wins on yellowness alone: cells the game greys
    # out (every copy of the selected digit) must not compete with it.
    yellow_only = max(float(bg[2]) - 128 for bg in bgs.values()) > 20
    best, score, runner = None, 0.0, 0.0
    for r in range(9):
        for c in range(9):
            bg = bgs[(r, c)]
            v = float(bg[2] - 128)
            if not yellow_only:
                v += 0.3 * max(0.0, float(gbg[0]) - float(bg[0]))
            if v > score:
                best, score, runner = (r, c), v, score
            elif v > runner:
                runner = v
    if score > 12 and score > runner + 3:
        return best
    return None


def occupied_cells(warped: np.ndarray) -> set:
    """Cells whose centre differs from their own background. Region-border
    glows and highlights sit at the cell edges, so they don't count."""
    bg, centres = grid_background(warped)
    out = set()
    for i, x in enumerate(centres):
        cbg = cell_background(warped, i // 9, i % 9, bg)
        if (np.linalg.norm(x - cbg, axis=2) > 40).mean() > 0.12:
            out.add((i // 9, i % 9))
    return out


def selected_pad_digit(img: np.ndarray, reading: "GridReading") -> Optional[int]:
    """The pad button the game shows as selected (black outline), if any.
    While one is selected, a click on a cell PLACES that digit ("digit first"
    mode), so it must be released before playing."""
    if not reading.pad:
        return None
    side = float(np.linalg.norm(reading.corners[1] - reading.corners[0])) / 9
    # 1) the active button is drawn dark (navy) while the others stay bright
    hsv_all = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    bright = []
    for x, y in reading.pad:
        h = max(2, int(side * 0.3))
        p = hsv_all[max(0, int(y - h)):int(y + h), max(0, int(x - h)):int(x + h)]
        blue = p[p[:, :, 1] > 90]
        bright.append(float(np.median(blue[:, 2])) if len(blue) else np.nan)
    if not np.isnan(bright).any():
        k = int(np.argmin(bright))
        others = [b for i, b in enumerate(bright) if i != k]
        if bright[k] < 0.75 * float(np.median(others)) and min(others) > 0.85 * float(np.median(others)):
            return k + 1
    # 2) inactive game window: the selected button keeps a black outline
    scores = []
    for x, y in reading.pad:
        hw, hh = side * 0.75, side * 1.0
        x0, y0 = max(0, int(x - hw)), max(0, int(y - hh))
        patch = img[y0:int(y + hh), x0:int(x + hw)]
        if patch.size == 0:
            return None
        hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
        blue = ((hsv[:, :, 1] > 90) & (hsv[:, :, 2] > 60)).astype(np.uint8)
        n, lbl, st, _ = cv2.connectedComponentsWithStats(blue, 8)
        cx, cy = int(x) - x0, int(y) - y0
        # the button = the biggest blue blob whose box holds the centre (the
        # centre itself may fall on the glyph or inside a hole of a 4, 6, 8...)
        around = [i for i in range(1, n) if st[i][0] <= cx < st[i][0] + st[i][2]
                  and st[i][1] <= cy < st[i][1] + st[i][3]]
        k = max(around, key=lambda i: st[i][4]) if around else 0
        if k == 0:
            scores.append(0.0)
            continue
        bx, by, bw, bh = st[k][:4]
        b = max(2, int(side * 0.08))
        ring = np.zeros(blue.shape, bool)
        ring[max(0, by - b):by + bh + b, max(0, bx - b):bx + bw + b] = True
        ring[by:by + bh, bx:bx + bw] = False
        g = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
        scores.append(float((g[ring] < 50).mean()) if ring.any() else 0.0)
    order = np.argsort(scores)[::-1]
    best, second = scores[order[0]], scores[order[1]]
    if best > 0.12 and best > 1.4 * second:
        return int(order[0]) + 1
    return None


def recognise_with_pad(warped: np.ndarray, templates: np.ndarray, ignore=()):
    digits = [[0] * 9 for _ in range(9)]
    conf = [[1.0] * 9 for _ in range(9)]
    occupied = occupied_cells(warped)
    gbg, _ = grid_background(warped)
    for r in range(9):
        for c in range(9):
            if (r, c) in ignore or (r, c) not in occupied:
                continue
            cell = warped[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
            g = extract_shape(cell, in_grid=True, bg=cell_background(warped, r, c, gbg))
            if g is None:
                continue
            feats, colours = templates
            d = np.linalg.norm(feats - _shape_features(*g), axis=1)
            # charms: compare body colours too (skip for plain digits, which are
            # dark on the grid but white on the buttons)
            ccell = np.hypot(*g[2])
            ctemp = np.hypot(colours[:, 0], colours[:, 1])
            if ccell > 20:
                cd = np.linalg.norm(colours - g[2], axis=1) / 25.0
                d = d + np.where(ctemp > 20, cd, 3.0)
            order = np.argsort(d)
            digits[r][c] = int(order[0]) + 1
            conf[r][c] = float(min(1.0, (d[order[1]] - d[order[0]]) / (d[order[0]] + 1e-6)))
    return digits, conf


# --------------------------------------------------------------------------
# Ice Breaker
# --------------------------------------------------------------------------

def detect_ice(warped: np.ndarray) -> set:
    """Cells covered by ice: saturated cyan blocks (not the pale Mosaic tiles)."""
    hsv = cv2.cvtColor(warped, cv2.COLOR_BGR2HSV)
    ice = set()
    m = CELL // 8
    for r in range(9):
        for c in range(9):
            cell = hsv[r * CELL + m:(r + 1) * CELL - m, c * CELL + m:(c + 1) * CELL - m]
            h, s, v = cell[:, :, 0], cell[:, :, 1], cell[:, :, 2]
            cyan = (h >= 80) & (h <= 105) & (s >= 70) & (v >= 200)
            if cyan.mean() > 0.65:     # an ice block fills the cell; a cyan moon symbol does not
                ice.add((r, c))
    return ice


# --------------------------------------------------------------------------

def _solvable(digits, regions):
    return not find_conflicts(digits, regions) and solve(digits, regions) is not None


def read_sudoku(img: np.ndarray, grid_index: Optional[int] = None, regular: bool = False,
                ocr: str = "knn") -> GridReading:
    if grid_index is None:
        # several grids visible (e.g. another app showing a Sudoku): prefer the
        # one with Microsoft Sudoku's 1-9 pad under it
        first = None
        for i in range(4):
            try:
                rd = read_sudoku(img, i, regular, ocr)
            except RuntimeError:
                break
            if rd.pad is not None:
                return rd
            first = first or rd
        if first is None:
            raise RuntimeError("no Sudoku grid found in the image")
        return first
    corners, warped = locate_grid(img, grid_index)
    ice = detect_ice(warped)
    if regular or ice:          # Ice Breaker grids are classic 3x3
        regions, method = [row[:] for row in STANDARD_REGIONS], "standard"
    else:
        regions, method = detect_regions(warped)
    reading = GridReading([[0] * 9 for _ in range(9)], regions, corners, warped, [], method, ice)
    reading.pad = find_number_pad(img, reading)
    reading.pad_selected = selected_pad_digit(img, reading)

    # Two independent readers: matching against the game's own 1-9 buttons
    # (exact on every real screenshot, any theme) and a font-trained OCR
    # (for pictures without the pad). The first one giving a valid puzzle wins.
    candidates = []
    if reading.pad:
        templates = pad_templates(img, reading, reading.pad)
        if templates is not None:
            pd, pc = recognise_with_pad(warped, templates, ice)
            candidates.append(("pad", pd, pc))
    digits, conf = recognise_digits(warped, ocr)
    candidates.append(("font", digits, conf))
    for _, d, _ in candidates:
        for (r, c) in ice:
            d[r][c] = 0
    chosen = next((cand for cand in candidates if _solvable(cand[1], regions)), None)
    if chosen is None:
        chosen = max(candidates, key=lambda t: np.mean([x for row in t[2] for x in row]))
    reading.digit_method, reading.digits, reading.confidence = chosen
    return reading
