"""Tests: run with  python -m pytest vision/tests"""

import glob
import os
import random
import sys

import cv2
import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sudoku_auto.solver import STANDARD_REGIONS, count_solutions, parse_grid_text, format_grid, solve  # noqa: E402
from sudoku_auto.vision import read_sudoku  # noqa: E402

SHOTS = os.path.join(HERE, "data")

PUZZLE = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0], [6, 0, 0, 1, 9, 5, 0, 0, 0], [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3], [4, 0, 0, 8, 0, 3, 0, 0, 1], [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0], [0, 0, 0, 4, 1, 9, 0, 0, 5], [0, 0, 0, 0, 8, 0, 0, 7, 9],
]

# irregular puzzle from screenshots/irregular-boxes-screenshot.png
IRR_TEXT = """
.1.7.....
.2469.8..
.45.82.1.
1.7....9.
73.2.945.
.8...7.65
.5.97.184
6.1.2534.
.7...8.2.
AAAABBBBC
DAAABBBBC
DDAAEBCCC
DDDEEEECC
FDDDEECCG
FFFFEEHHG
IFFFHHHHG
IIFIHHGHG
IIIIIGGGG
"""


def test_solver_regular():
    sol = solve(PUZZLE)
    assert sol[0] == [5, 3, 4, 6, 7, 8, 9, 1, 2]
    assert count_solutions(PUZZLE) == 1


def test_solver_irregular_and_text_roundtrip():
    digits, regions = parse_grid_text(IRR_TEXT)
    sol = solve(digits, regions)
    assert sol[0] == [8, 1, 9, 7, 4, 6, 5, 3, 2]
    assert parse_grid_text(format_grid(digits, regions)) == (digits, regions)


@pytest.mark.parametrize("name", ["regular", "irregular-boxes"])
def test_repo_screenshots(name):
    img = cv2.imread(os.path.join(SHOTS, f"{name}-screenshot.png"))
    puzzle = read_sudoku(img, grid_index=0)
    shown = read_sudoku(img, grid_index=1)           # "First Solution Found" grid
    assert puzzle.regions == shown.regions
    assert solve(puzzle.digits, puzzle.regions) == shown.digits
    if name == "irregular-boxes":
        assert (puzzle.digits, puzzle.regions) == parse_grid_text(IRR_TEXT)


# ---------------------------------------------------------------- synthetic

def _test_fonts():
    pats = ["/usr/share/fonts/**/OpenSans*.ttf", "/usr/share/fonts/**/Roboto*.ttf",
            "/usr/share/fonts/**/Carlito-Regular.ttf", r"C:\Windows\Fonts\segoeui.ttf"]
    files = [f for p in pats for f in glob.glob(p, recursive=True) if "Italic" not in f]
    return files or [None]


IRREGULAR = parse_grid_text(IRR_TEXT)[1]


def render_ms_like(digits, regions, font_path, scale=1.0, seed=0):
    """Draw a grid in the style of Microsoft Sudoku inside a fake window."""
    from PIL import Image, ImageDraw, ImageFont
    rnd = random.Random(seed)
    cell = int(70 * scale)
    side = cell * 9
    W, H = side + int(400 * scale), side + int(260 * scale)
    im = Image.new("RGB", (W, H), (243, 243, 243))
    d = ImageDraw.Draw(im)
    ox, oy = int(60 * scale), int(150 * scale)
    # toolbar / buttons around the grid
    d.rectangle([0, 0, W, int(50 * scale)], fill=(32, 32, 32))
    for i in range(9):
        x = ox + side + int(40 * scale)
        d.rectangle([x, oy + i * cell, x + cell, oy + i * cell + cell - 8], outline=(120, 120, 120), width=2)
    font = ImageFont.truetype(font_path, int(cell * 0.62)) if font_path else ImageFont.load_default()
    small = ImageFont.truetype(font_path, int(cell * 0.22)) if font_path else ImageFont.load_default()
    d.rectangle([ox, oy, ox + side, oy + side], fill=(255, 255, 255))
    sel = (rnd.randrange(9), rnd.randrange(9))
    for r in range(9):
        for c in range(9):
            x, y = ox + c * cell, oy + r * cell
            if (r, c) == sel:
                d.rectangle([x, y, x + cell, y + cell], fill=(204, 228, 247))
            if digits[r][c]:
                col = (0, 0, 0) if (r + c) % 3 else (0, 90, 180)   # givens vs entered
                d.text((x + cell / 2, y + cell / 2), str(digits[r][c]), font=font, fill=col, anchor="mm")
            elif rnd.random() < 0.3:                                  # pencil marks
                for k in rnd.sample(range(1, 10), 3):
                    px = x + ((k - 1) % 3 + 0.5) * cell / 3
                    py = y + ((k - 1) // 3 + 0.5) * cell / 3
                    d.text((px, py), str(k), font=small, fill=(110, 110, 110), anchor="mm")
    thin, thick = max(1, int(1 * scale)), max(3, int(4 * scale))
    for r in range(9):
        for c in range(9):
            x, y = ox + c * cell, oy + r * cell
            if c < 8:
                w = thick if regions[r][c] != regions[r][c + 1] else thin
                d.line([x + cell, y, x + cell, y + cell], fill=(40, 40, 40) if w == thick else (190, 190, 190), width=w)
            if r < 8:
                w = thick if regions[r][c] != regions[r + 1][c] else thin
                d.line([x, y + cell, x + cell, y + cell], fill=(40, 40, 40) if w == thick else (190, 190, 190), width=w)
    d.rectangle([ox, oy, ox + side, oy + side], outline=(40, 40, 40), width=thick)
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)


@pytest.mark.parametrize("font", _test_fonts())
@pytest.mark.parametrize("scale", [0.7, 1.0, 1.5])
@pytest.mark.parametrize("kind", ["regular", "irregular"])
def test_ms_like(font, scale, kind):
    if kind == "regular":
        digits, regions = PUZZLE, STANDARD_REGIONS
    else:
        digits, regions = parse_grid_text(IRR_TEXT)
    img = render_ms_like(digits, regions, font, scale, seed=int(scale * 10))
    rd = read_sudoku(img)
    assert rd.regions == regions, rd.region_method
    assert rd.digits == digits
    # the cell centres map back into the right place on screen
    x, y = rd.cell_center(0, 0)
    cell = 70 * scale
    assert abs(x - (60 * scale + cell / 2)) < cell * 0.2
    assert abs(y - (150 * scale + cell / 2)) < cell * 0.2


def test_perspective_photo():
    img = render_ms_like(PUZZLE, STANDARD_REGIONS, _test_fonts()[0], 1.0)
    h, w = img.shape[:2]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[40, 30], [w - 10, 0], [w - 60, h - 20], [0, h - 40]])
    photo = cv2.warpPerspective(img, cv2.getPerspectiveTransform(src, dst), (w, h), borderValue=(90, 90, 90))
    photo = cv2.GaussianBlur(photo, (3, 3), 0)
    rd = read_sudoku(photo, regular=True)
    assert rd.digits == PUZZLE


def test_dark_mode():
    img = 255 - render_ms_like(parse_grid_text(IRR_TEXT)[0], IRREGULAR, _test_fonts()[0], 1.0)
    rd = read_sudoku(img)
    assert (rd.digits, rd.regions) == parse_grid_text(IRR_TEXT)


