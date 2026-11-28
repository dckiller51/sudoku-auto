"""A tiny stand-in for Microsoft Sudoku, following the behaviour measured on
the real game: click a cell then a pad button; iced cells can't be selected;
a correct digit cracks the ice on its row and column; the board disappears
when the goal is reached."""

import glob

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sudoku_auto.game import Capture
from sudoku_auto.solver import STANDARD_REGIONS, solve


def _font(size):
    for pat in ["/usr/share/fonts/**/Carlito-Regular.ttf", "/usr/share/fonts/**/DejaVuSans.ttf",
                r"C:\Windows\Fonts\segoeui.ttf"]:
        f = glob.glob(pat, recursive=True)
        if f:
            return ImageFont.truetype(f[0], size)
    return ImageFont.load_default()


class FakeGame:
    CELL, OX, OY = 40, 30, 120

    def __init__(self, puzzle, regions=STANDARD_REGIONS, ice=None, goal_ice=None,
                 drop_every=0, origin=(500, 300), digit_first=False):
        self.grid = [row[:] for row in puzzle]
        self.regions = regions
        self.solution = solve(puzzle, regions)
        self.ice = dict(ice or {})          # cell -> layers left
        self.goal_ice = goal_ice
        self.broken = 0
        self.selected = None
        self.errors = 0
        self.clicks = 0
        self.drop_every = drop_every        # simulate lost clicks
        self.origin = origin
        self.over = False
        self.digit_mode = None              # pad button left selected
        self.highlight = None               # digit whose cells are shown grey
        self.user = set()                   # cells filled by the player
        self.digit_first = digit_first      # game setting: pad picks the digit

    # geometry of the fake window (image coordinates)
    def cell_xy(self, r, c):
        return self.OX + (c + 0.5) * self.CELL, self.OY + (r + 0.5) * self.CELL

    def pad_xy(self, d):
        return self.OX + (d - 0.5) * self.CELL, self.OY + 9 * self.CELL + 0.9 * self.CELL

    def render(self) -> np.ndarray:
        C, ox, oy = self.CELL, self.OX, self.OY
        W, H = ox * 2 + 9 * C + 120, oy + 11 * C + 60
        im = Image.new("RGB", (W, H), (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 40], fill=(0, 70, 160))
        if self.over:
            d.text((40, 200), "Défi terminé", font=_font(30), fill=(0, 0, 0))
            return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
        font = _font(int(C * 0.65))
        for r in range(9):
            for c in range(9):
                x, y = ox + c * C, oy + r * C
                if (r, c) == self.selected:
                    d.rectangle([x, y, x + C, y + C], fill=(255, 236, 150))
                elif self.highlight and self.grid[r][c] == self.highlight:
                    d.rectangle([x, y, x + C, y + C], fill=(205, 205, 205))
                if (r, c) in self.ice:
                    d.rectangle([x + 2, y + 2, x + C - 2, y + C - 2], fill=(140, 220, 245))
                    for k in range(3 - self.ice[(r, c)]):   # cracks
                        d.line([x + 6, y + 8 + 9 * k, x + C - 8, y + 14 + 9 * k], fill=(230, 250, 255), width=1)
                elif self.grid[r][c]:
                    col = (60, 120, 220) if (r, c) in self.user else (0, 0, 0)
                    d.text((x + C / 2, y + C / 2), str(self.grid[r][c]), font=font, fill=col, anchor="mm")
        for i in range(10):
            w = 3 if i % 3 == 0 else 1
            col = (20, 40, 110) if w == 3 else (200, 200, 200)
            d.line([ox + i * C, oy, ox + i * C, oy + 9 * C], fill=col, width=w)
            d.line([ox, oy + i * C, ox + 9 * C, oy + i * C], fill=col, width=w)
        for k in range(1, 10):                      # the 1-9 pad
            x, y = self.pad_xy(k)
            # the active digit button is drawn dark navy, as in the real game
            d.rectangle([x - C / 2 + 2, y - C * 0.6, x + C / 2 - 2, y + C * 0.6],
                        fill=(15, 40, 105) if self.digit_mode == k else (20, 90, 200))
            d.text((x, y), str(k), font=font, fill=(255, 255, 255), anchor="mm")
        return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)

    def capture(self) -> Capture:
        return Capture(self.render(), self.origin, 1.0)

    # mouse
    def click(self, sx, sy):
        self.clicks += 1
        if self.drop_every and self.clicks % self.drop_every == 0:
            return                                   # lost during an animation
        x, y = sx - self.origin[0], sy - self.origin[1]
        C = self.CELL
        c, r = int((x - self.OX) // C), int((y - self.OY) // C)
        if 0 <= r < 9 and 0 <= c < 9:
            if (r, c) in self.ice:
                return
            if self.digit_mode:                       # digit-first mode: the click places it
                if not self.grid[r][c]:
                    self._place(r, c, self.digit_mode)
                return
            if not self.grid[r][c] or (r, c) in self.user:
                self.selected = (r, c)
            return
        for k in range(1, 10):
            px, py = self.pad_xy(k)
            if abs(x - px) < C / 2 and abs(y - py) < C * 0.6:
                if self.selected and not self.digit_first:
                    r, c = self.selected
                    self.selected = None
                    if (r, c) in self.user and self.grid[r][c] == k:
                        self.grid[r][c] = 0               # same digit again: erased
                        self.user.discard((r, c))
                    elif not self.grid[r][c]:
                        self._place(r, c, k)
                else:                                     # toggle digit-first mode
                    self.digit_mode = None if self.digit_mode == k else k
                    self.highlight = self.digit_mode
                return

    def key(self, name):
        """Numeric keypad digit: fills the selected cell (game behaviour)."""
        self.clicks += 1
        if self.drop_every and self.clicks % self.drop_every == 0:
            return
        if name.startswith("num") and self.selected:
            r, c = self.selected
            if not self.grid[r][c]:
                self._place(r, c, int(name[3:]))

    def _place(self, r, c, k):
        if self.solution[r][c] == k:
            self.grid[r][c] = k
            self.user.add((r, c))
            self.highlight = k
            for cell in list(self.ice):           # shockwave on row and column
                if cell[0] == r or cell[1] == c:
                    self.ice[cell] -= 1
                    if self.ice[cell] <= 0:
                        del self.ice[cell]
                        self.broken += 1
        else:
            self.errors += 1
        if self.goal_ice and self.broken >= self.goal_ice:
            self.over = True
        if all(all(row) for row in self.grid):
            self.over = True
