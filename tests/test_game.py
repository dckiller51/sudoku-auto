import os
import sys

import cv2
import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from simulator import FakeGame  # noqa: E402
from sudoku_auto.game import choose_move, ice_score, play  # noqa: E402
from sudoku_auto.solver import STANDARD_REGIONS, count_solutions, format_grid, solve  # noqa: E402
from sudoku_auto.vision import read_sudoku, selected_cell  # noqa: E402

DATA = os.path.join(HERE, "data")

PUZZLE = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0], [6, 0, 0, 1, 9, 5, 0, 0, 0], [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3], [4, 0, 0, 8, 0, 3, 0, 0, 1], [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0], [0, 0, 0, 4, 1, 9, 0, 0, 5], [0, 0, 0, 0, 8, 0, 0, 7, 9],
]

# ----------------------------------------------------- real screenshots

EXPECTED = {
    "classic-grandmaster": "2...178..\n...2..5.7\n.9..4....\n...4.2..6\n....7..9.\n439......\n.657.....\n..39.17..\n12.....5.",
    "theme-mosaic": "classic-grandmaster",
    "theme-blackwhite": "classic-grandmaster",
    "theme-symbols": "classic-grandmaster",
    "classic-4k": "classic-grandmaster",
    "irregular-1": "....65.1.\n7.432...9\n5312768.4\n.86.3.1.7\n...4.....\n1..78..4.\n64281793.\n357....81\n89..4.7.2",
    "irregular-2": "8325....7\n.46.8.3..\n75..64923\n.....7.86\n165..2.34\n4.9...7.5\n397..625.\n..3.7.5..\n.786314..",
    "icebreaker": ".83.7....\n9...4....\n2.4...7.8\n3..46.51.\n....32.4.\n8.67.5392\n.18.97..3\n53.6.4.8.\n42.38...5",
}
ICE = {(0, 6), (2, 3), (3, 8), (4, 6), (6, 3), (6, 6), (8, 7)}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_real_microsoft_sudoku(name):
    img = cv2.imread(os.path.join(DATA, f"{name}.png"))
    rd = read_sudoku(img)
    exp = EXPECTED[name]
    exp = EXPECTED.get(exp, exp)
    assert format_grid(rd.digits).replace(" ", "") == exp
    assert count_solutions(rd.digits, rd.regions) == 1
    assert rd.pad is not None and len(rd.pad) == 9
    assert (rd.ice == ICE) if name == "icebreaker" else not rd.ice
    assert rd.digit_method == "pad"
    # the font-based reader must agree on every digit theme (cross-check)
    from sudoku_auto.vision import recognise_digits
    if name not in ("theme-symbols",):
        fd, _ = recognise_digits(rd.warped)
        wrong = [(r, c) for r in range(9) for c in range(9)
                 if (r, c) not in rd.ice and fd[r][c] != rd.digits[r][c]]
        assert len(wrong) <= 1, wrong



def test_irregular_with_highlighted_cells():
    """Windowed game, digit 3 highlighted in dark grey everywhere, the
    selected cell's row and box tinted grey, pad buttons with remaining
    counts: the boxes must still come from the borders, not the greys."""
    rd = read_sudoku(cv2.imread(os.path.join(DATA, "irregular-highlighted.jpg")))
    assert rd.region_method == "borders"
    assert format_grid(rd.digits).replace(" ", "") == (
        "678..3...\n.298..5..\n.84.6..3.\n9135246.8\n.62.58..9\n"
        ".3521.8..\n.5.4..783\n8.7..9..1\n79.3.5412")
    assert count_solutions(rd.digits, rd.regions) == 1
    assert rd.digit_method == "pad" and rd.pad_selected is None
    assert selected_cell(rd.warped) == (3, 2)

@pytest.mark.parametrize("scale", [1.8, 2.76])
@pytest.mark.parametrize("name", ["theme-symbols", "icebreaker", "irregular-1"])
def test_high_dpi_screens(name, scale):
    """4K screens at 175-250 % scaling: captures 2-3x larger than the tests."""
    img = cv2.imread(os.path.join(DATA, f"{name}.png"))
    big = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    rd = read_sudoku(big)
    exp = EXPECTED.get(EXPECTED[name], EXPECTED[name])
    assert format_grid(rd.digits).replace(" ", "") == exp
    assert rd.digit_method == "pad" and len(rd.pad) == 9


def test_ice_strategy_matches_what_worked_by_hand():
    rd = read_sudoku(cv2.imread(os.path.join(DATA, "icebreaker.png")))
    # after the two probing moves made by hand (r1c1=1, r8c9=9) the best
    # move was r9c7=6, hitting 4 iced cells
    digits = [row[:] for row in rd.digits]
    digits[0][0], digits[7][8] = 1, 9
    move = choose_move(digits, rd.ice, rd.regions)
    assert ice_score(move, rd.ice) == 4 and move == (8, 6)


def test_rows_strategy_finishes_shortest_row_first():
    digits = [row[:] for row in PUZZLE]
    sol = solve(PUZZLE)
    digits[4] = sol[4][:]
    digits[4][2] = 0                       # row 5 has one gap left
    assert choose_move(digits, set(), STANDARD_REGIONS) == (4, 2)


# ------------------------------------------------- full game, simulated

class Clicker:
    def __init__(self, game):
        self.game = game

    def click(self, x, y):
        self.game.click(x, y)

    def key(self, name):
        self.game.key(name)


@pytest.fixture(params=["keyboard", "pad"])
def input_mode(request):
    return request.param


def _play(game, **kw):
    first = read_sudoku(game.capture().image)
    sol = solve(first.digits, first.regions)
    return play(game.capture, Clicker(game), sol, first.regions, delay=0,
                log=lambda m: None, sleep=lambda s: None, **kw)


@pytest.mark.parametrize("digit_first", [False, True])
def test_simulated_classic_game_is_completed_without_errors(digit_first, input_mode):
    """Both input settings of the game: cell first, and digit first (where a
    "cell then digit" player puts every digit one move late)."""
    game = FakeGame(PUZZLE, digit_first=digit_first)
    res = _play(game, input_mode=input_mode)
    assert game.errors == 0 and game.over and res.finished
    assert res.moves == sum(row.count(0) for row in PUZZLE)


@pytest.mark.parametrize("digit_first", [False, True])
@pytest.mark.parametrize("drop", [7, 5])
def test_simulated_game_with_lost_clicks_still_completes(drop, digit_first, input_mode):
    """A lost cell click turns the pad click into "digit first" mode (as in the
    real game); the player must notice, release the button and carry on."""
    game = FakeGame(PUZZLE, drop_every=drop, digit_first=digit_first)
    res = _play(game, input_mode=input_mode)
    assert game.errors == 0 and game.over and res.finished, res.message


def test_selected_pad_button_detected_on_real_capture():
    from sudoku_auto.vision import selected_pad_digit
    sel = read_sudoku(cv2.imread(os.path.join(DATA, "classic-4k-pad5-selected.png")))
    assert sel.pad_selected == 5               # black outline (inactive window)
    act = cv2.imread(os.path.join(DATA, "classic-pad1-active.png"))
    assert read_sudoku(act).pad_selected == 1  # dark button (active window)
    big = cv2.resize(act, None, fx=2.76, fy=2.76, interpolation=cv2.INTER_CUBIC)
    assert read_sudoku(big).pad_selected == 1
    for name in ("classic-4k", "classic-grandmaster", "theme-symbols", "icebreaker", "irregular-2"):
        rd = read_sudoku(cv2.imread(os.path.join(DATA, f"{name}.png")))
        assert rd.pad_selected is None, name
    assert selected_pad_digit is not None


def test_grey_highlighted_cells_are_still_read():
    """After a move the game greys every cell holding the same digit."""
    img = cv2.imread(os.path.join(DATA, "classic-grandmaster.png"))
    rd = read_sudoku(img)
    out = img.copy()
    for r in range(9):
        for c in range(9):
            if rd.digits[r][c] == 7:
                x, y = rd.cell_center(r, c)
                h = int(np.linalg.norm(rd.corners[1] - rd.corners[0]) / 9 / 2) - 2
                patch = out[int(y) - h:int(y) + h, int(x) - h:int(x) + h]
                light = patch.min(axis=2) > 200
                patch[light] = (205, 205, 205)
    assert read_sudoku(out).digits == rd.digits


def test_simulated_ice_breaker_meets_move_limit(input_mode):
    ice = {(0, 2): 2, (2, 5): 2, (4, 4): 1, (6, 0): 2, (7, 7): 2, (8, 3): 1}
    puzzle = [row[:] for row in PUZZLE]
    for (r, c) in ice:
        puzzle[r][c] = 0
    game = FakeGame(puzzle, ice=ice, goal_ice=len(ice))
    res = _play(game, input_mode=input_mode)
    assert game.over and game.broken == len(ice) and game.errors == 0
    assert res.moves <= 8          # far fewer than filling the grid in order


def test_prefers_the_game_grid_over_another_bigger_grid():
    """Sudoku Auto's own (empty) grid may be on screen next to the game."""
    game = cv2.imread(os.path.join(DATA, "classic-grandmaster.png"))
    h, w = game.shape[:2]
    canvas = np.full((h + 100, w + 700, 3), 245, np.uint8)
    canvas[50:50 + h, 700:700 + w] = game
    S = 64                                   # a bigger, empty 9x9 grid on the left
    for i in range(10):
        t = 3 if i % 3 == 0 else 1
        cv2.line(canvas, (40 + i * S, 60), (40 + i * S, 60 + 9 * S), (110, 60, 30), t)
        cv2.line(canvas, (40, 60 + i * S), (40 + 9 * S, 60 + i * S), (110, 60, 30), t)
    rd = read_sudoku(canvas)
    assert rd.pad is not None
    assert format_grid(rd.digits).replace(" ", "") == EXPECTED["classic-grandmaster"]


def test_cell_already_selected_in_cell_first_mode_is_played_first():
    game = FakeGame(PUZZLE)
    game.selected = (8, 0)                     # left selected by the user
    _play(game, max_moves=1, input_mode="pad")
    sol = solve(PUZZLE)
    assert game.grid[8][0] == sol[8][0] and game.errors == 0


def test_keyboard_mode_releases_a_pad_button_left_active():
    """If the user left a pad button active, a cell click would place that
    digit: the keyboard player must switch it off before anything else."""
    game = FakeGame(PUZZLE)
    game.digit_mode = 4
    res = _play(game, input_mode="keyboard")
    assert game.errors == 0 and game.over and res.finished
