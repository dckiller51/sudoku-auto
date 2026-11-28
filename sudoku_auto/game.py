"""Talking to Microsoft Sudoku: find its window, capture it, choose moves and
play them with the mouse and the keyboard.

Facts measured on the real game (Windows 11, 2026):
  * a move is "click the cell, then type the digit on the NUMERIC KEYPAD"
    (top-row digit keys type symbols on AZERTY; arrow keys do not move the
    selection);
  * clicking a pad button with no cell selected switches the game to
    "digit first" mode, where the next cell click places that digit;
  * inputs sent during an animation are lost: ~0.7 s between moves gives
    0 errors (0.45 s is too fast);
  * Ice Breaker: iced cells cannot be selected; a correct digit sends a
    shockwave along its ROW and COLUMN (not its box) that cracks the ice;
    challenges limit the number of moves ("break 7 ice in 12 moves");
  * other daily challenges ask for N completed rows with few errors.
"""

from __future__ import annotations

import platform
import time
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

import numpy as np

from .i18n import cell_name, t
from .solver import solve
from .vision import GridReading, read_sudoku, selected_cell

WINDOW_TITLE = "Microsoft Sudoku"
IS_WINDOWS = platform.system() == "Windows"

Cell = Tuple[int, int]


# --------------------------------------------------------------- strategy

def ice_score(cell: Cell, ice: Sequence[Cell]) -> int:
    """Number of iced cells a correct digit in ``cell`` would hit."""
    r, c = cell
    return sum(1 for (ir, ic) in ice if ir == r or ic == c)


def unit_cells(kind: str, i: int, regions) -> List[Cell]:
    if kind == "row":
        return [(i, c) for c in range(9)]
    if kind == "col":
        return [(r, i) for r in range(9)]
    return [(r, c) for r in range(9) for c in range(9) if regions[r][c] == i]


def choose_move(digits, ice, regions, order: str = "rows") -> Optional[Cell]:
    """Pick the next cell to fill.

    Ice Breaker: the empty cell whose row and column hold the most ice.
    Otherwise: finish the unit (row / column / box) closest to completion
    first, which is what "complete N lines" challenges reward and is a fine
    order for a normal game too."""
    empties = [(r, c) for r in range(9) for c in range(9)
               if not digits[r][c] and (r, c) not in ice]
    if not empties:
        return None
    if ice:
        best = max(empties, key=lambda rc: (ice_score(rc, ice), -rc[0], -rc[1]))
        if ice_score(best, ice) > 0:
            return best
    kind = {"rows": "row", "cols": "col", "boxes": "box"}.get(order, "row")
    units = []
    for i in range(9):
        cells = [rc for rc in unit_cells(kind, i, regions) if rc in empties]
        if cells:
            units.append((len(cells), i, sorted(cells)))
    units.sort()
    return units[0][2][0]


# ----------------------------------------------------------------- screen

@dataclass
class Capture:
    image: np.ndarray            # BGR
    origin: Tuple[int, int]      # screen position of the image's top-left pixel
    scale: float = 1.0           # image pixels per screen unit (2 on Retina)

    def to_screen(self, x: float, y: float) -> Tuple[int, int]:
        return int(round(self.origin[0] + x / self.scale)), int(round(self.origin[1] + y / self.scale))


def enable_dpi_awareness():
    """Screenshots and clicks must use the same (physical) pixels."""
    if IS_WINDOWS:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def find_game_window():
    """Return (hwnd, (left, top, right, bottom)) of Microsoft Sudoku, or None."""
    if not IS_WINDOWS:
        return None
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value.strip() == WINDOW_TITLE:
                rect = wintypes.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                if rect.right - rect.left > 200 and rect.bottom - rect.top > 200:
                    found.append((hwnd, (rect.left, rect.top, rect.right, rect.bottom)))
        return True

    user32.EnumWindows(callback, 0)
    if not found:
        return None
    return max(found, key=lambda f: (f[1][2] - f[1][0]) * (f[1][3] - f[1][1]))


def bring_to_front(hwnd):
    """Put the game in front of every other window. Windows refuses
    SetForegroundWindow to a process that is not in front, so borrow the
    foreground thread's input queue and toggle "topmost" as well."""
    import ctypes
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)            # SW_RESTORE
    fg = user32.GetForegroundWindow()
    fg_thread = user32.GetWindowThreadProcessId(fg, None)
    me = kernel32.GetCurrentThreadId()
    attached = bool(fg_thread and fg_thread != me and user32.AttachThreadInput(fg_thread, me, True))
    try:
        user32.keybd_event(0x12, 0, 0, 0)    # a tap on Alt also unlocks focus changes
        user32.keybd_event(0x12, 0, 2, 0)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        flags = 0x0001 | 0x0002 | 0x0040      # SWP_NOSIZE | SWP_NOMOVE | SWP_SHOWWINDOW
        user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, flags)   # HWND_TOPMOST
        user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, flags)   # HWND_NOTOPMOST
    finally:
        if attached:
            user32.AttachThreadInput(fg_thread, me, False)
    time.sleep(0.4)


def window_at(x: int, y: int):
    """Top-level window under a screen point (Windows only)."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    user32.GetAncestor.restype = wintypes.HWND
    h = user32.WindowFromPoint(wintypes.POINT(int(x), int(y)))
    return user32.GetAncestor(h, 2) if h else None   # GA_ROOT


def capture_screen(region=None) -> Capture:
    import mss
    factory = getattr(mss, "MSS", None) or mss.mss      # mss.mss() is deprecated
    with factory() as sct:
        if region is None:
            mon = sct.monitors[0]
        else:
            l, t, r, b = region
            mon = {"left": l, "top": t, "width": r - l, "height": b - t}
        shot = np.asarray(sct.grab(mon))[:, :, :3].copy()
    return Capture(shot, (mon["left"], mon["top"]), shot.shape[1] / mon["width"])


def capture_game(activate: bool = True, settle: float = 0.8) -> Capture:
    """Capture the Microsoft Sudoku window (or the whole screen if not found)."""
    win = find_game_window()
    if win is None:
        return capture_screen()
    hwnd, rect = win
    if activate:
        bring_to_front(hwnd)
        time.sleep(settle)           # let the window finish coming to the front
        win = find_game_window() or win
        rect = win[1]
    return capture_screen(rect)


def read_game(capture: Callable[[], Capture], attempts: int = 3, wait: float = 0.7,
              sleep: Callable[[float], None] = time.sleep):
    """Capture and read the grid, retrying: a window still animating or briefly
    covered must not end a game. Returns (capture, reading); reading is None if
    every attempt failed (the capture is then the last one, for diagnosis)."""
    cap = None
    for i in range(attempts):
        cap = capture()
        try:
            return cap, read_sudoku(cap.image)
        except RuntimeError:
            if i + 1 < attempts:
                sleep(wait)
    return cap, None


def escape_pressed() -> bool:
    if IS_WINDOWS:
        import ctypes
        return bool(ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000)
    return False


class GameCovered(Exception):
    pass


class MouseClicker:
    """Clicks only where the game window really is on top: if another window
    covers the target point, it tries once to bring the game back, and
    otherwise raises GameCovered instead of clicking into that other window."""

    def __init__(self, hwnd=None):
        import pyautogui
        pyautogui.FAILSAFE = True          # mouse into a screen corner = stop
        pyautogui.PAUSE = 0
        self._pg = pyautogui
        self.hwnd = hwnd

    def _on_game(self, x, y):
        return self.hwnd is None or not IS_WINDOWS or int(window_at(x, y) or 0) == int(self.hwnd)

    def click(self, x: int, y: int):
        if not self._on_game(x, y):
            bring_to_front(self.hwnd)
            if not self._on_game(x, y):
                raise GameCovered(t("covered_click"))
        self._pg.click(x, y)

    def key(self, name: str):
        """Press a key, but only while the game is the active window."""
        if self.hwnd is not None and IS_WINDOWS:
            import ctypes
            if int(ctypes.windll.user32.GetForegroundWindow() or 0) != int(self.hwnd):
                bring_to_front(self.hwnd)
                if int(ctypes.windll.user32.GetForegroundWindow() or 0) != int(self.hwnd):
                    raise GameCovered(t("covered_key"))
        self._pg.press(name)


# ------------------------------------------------------------------- play

class Stopped(Exception):
    pass


@dataclass
class PlayResult:
    moves: int
    finished: bool
    message: str


def _confirm_error(capture, sleep, delay, cap, rd, solution, cell, on_error):
    """An apparent error is re-checked once a moment later: the victory
    animation (sparkles over the grid) or a redraw can fool one reading.
    Returns (stop_message or None, game_finished)."""
    if _check_board(cap, rd, solution, cell, None) is None:
        return None, False
    sleep(max(1.0, delay * 1.5))
    cap2, rd2 = read_game(capture, attempts=2, wait=1.0, sleep=sleep)
    if rd2 is None or rd2.pad is None:
        return None, True                          # the grid is gone: end screen
    return _check_board(cap2, rd2, solution, cell, on_error), False


def _check_board(cap, rd, solution, cell, on_error) -> Optional[str]:
    """After a move: any cell of the board that disagrees with the solution
    (not only the target) stops the game at once."""
    if rd is None or rd.pad is None:
        return None
    wrong = [(i, j, rd.digits[i][j]) for i in range(9) for j in range(9)
             if rd.digits[i][j] and rd.digits[i][j] != solution[i][j]]
    if not wrong:
        return None
    i, j, got = wrong[0]
    if on_error:
        on_error(cap.image, t("error_what", cell=cell_name(i, j), got=got, want=solution[i][j]))
    r, c = cell
    return t("error_found", cell=cell_name(i, j), got=got, want=solution[i][j], move=cell_name(r, c))


def play(capture: Callable[[], Capture], clicker, solution, regions,
         delay: float = 0.7, order: str = "rows", log: Callable[[str], None] = print,
         should_stop: Callable[[], bool] = lambda: False, max_moves: int = 250,
         sleep: Callable[[float], None] = time.sleep,
         on_error: Optional[Callable] = None, input_mode: str = "keyboard") -> PlayResult:
    """Fill the grid one move at a time, re-reading the screen before each move
    (the window may move, ice breaks, the game may end at any time)."""
    moves, placed, unseen, releases = 0, set(), {}, 0  # releases: failed digit picks in a row
    while moves < max_moves:
        if should_stop():
            return PlayResult(moves, False, t("stopped"))
        # the game shows a "Chargement..." screen for several seconds when it
        # comes back to the front: be patient before concluding it is over
        cap, rd = read_game(capture, attempts=12, wait=1.0, sleep=sleep)
        if rd is None:
            return PlayResult(moves, moves > 0, t("grid_closed") if moves
                              else t("grid_missing"))
        if rd.pad is None:
            cap, rd2 = read_game(capture, attempts=1, sleep=sleep)
            if rd2 is None or rd2.pad is None:
                return PlayResult(moves, moves > 0, t("pad_missing_end"))
            rd = rd2
        digits = [row[:] for row in rd.digits]
        # A cell we filled may read empty for a moment (animation, highlight).
        # Clicking it again could erase it, so only retry after two empty reads.
        for (r, c) in list(placed):  # noqa: B007
            if digits[r][c]:
                unseen.pop((r, c), None)
                continue
            unseen[(r, c)] = unseen.get((r, c), 0) + 1
            if unseen[(r, c)] >= 2:
                if unseen[(r, c)] > 4:
                    return PlayResult(moves, False, t("cell_refuses", cell=cell_name(r, c)))
                placed.discard((r, c))              # really lost: play it again
            else:
                digits[r][c] = solution[r][c]
        cell = choose_move(digits, rd.ice, regions, order)
        if cell is None:
            if any(unseen.get(p, 0) for p in placed):
                sleep(delay)
                continue                            # wait until our last moves show up
            return PlayResult(moves, True, t("grid_complete"))
        if input_mode == "keyboard":
            r, c = cell
            d = solution[r][c]
            # Keyboard input (measured on the real game): click the cell, then
            # type the digit on the NUMERIC KEYPAD. The keypad sends digits on
            # any layout (on AZERTY the top-row "3" key types a quote, which
            # the game ignores). The on-screen pad is never touched.
            if rd.pad_selected:
                # a pad button left active would make the cell click PLACE that
                # digit: switch it off first (clicking it again toggles it)
                releases += 1
                if releases > 3:
                    return PlayResult(moves, False, t("pad_stuck"))
                log(t("pad_release", d=rd.pad_selected))
                clicker.click(*cap.to_screen(*rd.pad[rd.pad_selected - 1]))
                sleep(delay)
                continue
            clicker.click(*cap.to_screen(*rd.cell_center(r, c)))
            sleep(delay * 0.6)
            if should_stop():
                return PlayResult(moves, False, t("stopped"))
            cap2, rd2 = read_game(capture, attempts=2, wait=0.5, sleep=sleep)
            if rd2 is None or rd2.pad is None:
                continue                            # popup, reload or end screen: re-check
            if rd2.pad_selected or rd2.digits[r][c]:
                continue                            # state changed: start this move again
            sel = selected_cell(rd2.warped)
            if sel is not None and sel != cell:
                releases += 1                       # the click was lost or landed elsewhere
                if releases > 4:
                    return PlayResult(moves, False, t("cant_select", cell=cell_name(r, c)))
                continue
            clicker.key(f"num{d}")
            placed.add(cell)
            unseen.pop(cell, None)
            releases = 0
            moves += 1
            extra = t("ice_extra", n=ice_score(cell, rd.ice)) if rd.ice else ""
            log(t("move_log", n=moves, cell=cell_name(r, c), d=d, extra=extra))
            sleep(delay)
            cap3, rd3 = read_game(capture, attempts=1, sleep=sleep)
            stop, done = _confirm_error(capture, sleep, delay, cap3, rd3, solution, cell, on_error)
            if done:
                return PlayResult(moves, True, t("grid_complete_end"))
            if stop:
                return PlayResult(moves, False, stop)
            continue
        # ---- "pad" mode: digit button first, then the cell ----
        if rd.pad_selected is None and not rd.ice:
            # "cell first" mode with a cell already selected: a pad click would
            # fill THAT cell, so play it (with its own digit) right away
            sel = selected_cell(rd.warped)
            if sel is not None and not digits[sel[0]][sel[1]]:
                cell = sel
        r, c = cell
        d = solution[r][c]
        # Digit first, then the cell. Microsoft Sudoku may be set to "digit
        # first" (the pad picks the current digit, a cell click places it);
        # in "cell first" mode a pad click with no cell selected switches to
        # that same behaviour. So this order works in both modes, whereas
        # "cell then digit" puts every digit one move late in digit-first mode.
        # Never click the digit that is already selected: that switches it off.
        if rd.pad_selected != d:
            clicker.click(*cap.to_screen(*rd.pad[d - 1]))
            sleep(delay * 0.7)
            if should_stop():
                return PlayResult(moves, False, t("stopped"))
            cap2, rd2 = read_game(capture, attempts=2, wait=0.5, sleep=sleep)
            if rd2 is not None and rd2.pad is not None and rd2.pad_selected != d:
                sleep(delay * 0.7)                  # animation still running? look again
                cap2, rd2 = read_game(capture, attempts=2, wait=0.5, sleep=sleep)
            if rd2 is None or rd2.pad is None:
                continue                            # popup or end screen: re-check
            if rd2.pad_selected != d:
                releases += 1                       # the click was lost: retry
                if releases > 4:
                    return PlayResult(moves, False, t("pad_wont", d=d))
                continue
            cap = cap2
            rd = rd2
            if rd.digits[r][c]:
                continue                            # board changed meanwhile
        active = rd.pad_selected
        clicker.click(*cap.to_screen(*rd.cell_center(r, c)))
        placed.add(cell)
        unseen.pop(cell, None)
        releases = 0
        moves += 1
        extra = t("ice_extra", n=ice_score(cell, rd.ice)) if rd.ice else ""
        log(t("move_log", n=moves, cell=cell_name(r, c), d=d, extra=t("active_extra", a=active) + extra))
        sleep(delay)
        # 3) check what really landed in the cell: stop at the first surprise
        cap3, rd3 = read_game(capture, attempts=1, sleep=sleep)
        stop, done = _confirm_error(capture, sleep, delay, cap3, rd3, solution, cell, on_error)
        if done:
            return PlayResult(moves, True, t("grid_complete_end"))
        if stop:
            return PlayResult(moves, False, stop)
    return PlayResult(moves, False, t("max_moves"))


def read_and_solve(img) -> Tuple[GridReading, Optional[list]]:
    rd = read_sudoku(img)
    return rd, solve(rd.digits, rd.regions)
