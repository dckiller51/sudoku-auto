"""Window of Sudoku Auto (tkinter, no extra GUI dependency)."""

from __future__ import annotations

import os
import queue
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

import cv2
import numpy as np

from . import KOFI_URL, __version__
from .game import (IS_WINDOWS, GameCovered, MouseClicker, bring_to_front, capture_game,
                   enable_dpi_awareness, escape_pressed, find_game_window, play, read_game)
from .i18n import (LANGUAGES, detect_language, get_language, load_settings, save_settings,
                   set_language, t)
from .solver import STANDARD_REGIONS, count_solutions, find_conflicts, solve
from .vision import read_sudoku

SPEEDS = {"careful": 1.0, "normal": 0.7}          # seconds between moves
ORDERS = ("rows", "cols", "boxes")
REGION_COLOURS = ["#e8f0fe", "#fdeee6", "#e9f7ec", "#fff6d6", "#f3e8fd",
                  "#e3f6f7", "#fde8ef", "#eef1e0", "#ececec"]
ACCENT = "#0a5bd3"
KOFI_RED = "#FF5E5B"
KOFI_RED_DARK = "#e04845"


def save_debug(image, name="SudokuAuto-capture.png") -> str:
    """Keep a capture for diagnosis: in the project's diag folder when run
    from the sources, otherwise in Documents."""
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "diag")
    folder = here if os.path.isdir(here) else os.path.join(os.path.expanduser("~"), "Documents")
    if not os.path.isdir(folder):
        folder = os.path.expanduser("~")
    path = os.path.join(folder, name)
    try:
        cv2.imencode(".png", image)[1].tofile(path)
    except Exception:
        return t("save_failed")
    return path


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.settings = load_settings()
        set_language(self.settings.get("language") or detect_language())
        root.minsize(780, 600)
        self.events: "queue.Queue" = queue.Queue()
        self.stop_flag = threading.Event()
        self.busy = False
        self.unlocked = False          # automatic play: locked until the warning is accepted
        self._thanked = False
        self.digits = [[0] * 9 for _ in range(9)]
        self.read_digits = [[0] * 9 for _ in range(9)]
        self.regions = [row[:] for row in STANDARD_REGIONS]
        self.ice = set()
        self.solution = None
        self.selected = None
        speed = self.settings.get("speed")
        order = self.settings.get("order")
        self.speed = tk.StringVar(value=speed if speed in SPEEDS else "normal")
        self.order = tk.StringVar(value=order if order in ORDERS else "rows")
        self.speed.trace_add("write", lambda *_: self._save())
        self.order.trace_add("write", lambda *_: self._save())
        self.root.bind("<Key>", self._on_key)
        self._build()
        self._redraw()
        root.after(100, self._poll)
        if not IS_WINDOWS:
            self.log(t("not_windows"))

    def _save(self):
        self.settings.update(language=get_language(), speed=self.speed.get(), order=self.order.get())
        save_settings(self.settings)

    # ------------------------------------------------------------- layout
    def _build(self):
        self.root.title(t("title", v=__version__))
        style = ttk.Style()
        style.configure("Big.TButton", font=("Segoe UI", 13, "bold"), padding=10)
        style.configure("TButton", padding=6)

        left = ttk.Frame(self.root, padding=12)
        left.grid(row=0, column=0, sticky="nsew")
        right = ttk.Frame(self.root, padding=(0, 12, 12, 12))
        right.grid(row=0, column=1, sticky="nsew")
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(left, width=432, height=432, bg="white", highlightthickness=0)
        self.canvas.grid(row=0, column=0)
        self.canvas.bind("<Button-1>", self._on_click)
        ttk.Label(left, foreground="#555", text=t("hint_edit"),
                  justify="center").grid(row=1, column=0, pady=(8, 0))

        # Ko-fi: big and visible under the grid
        kofi = tk.Frame(left, bg="#fff3f2", highlightthickness=1, highlightbackground="#ffc9c7")
        kofi.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        tk.Label(kofi, text=t("kofi_text"), bg="#fff3f2", fg="#7a2a28",
                 font=("Segoe UI", 10, "bold"), wraplength=420).pack(pady=(8, 4), padx=8)
        tk.Button(kofi, text=t("kofi_btn"), command=self.on_kofi, bg=KOFI_RED, fg="white",
                  activebackground=KOFI_RED_DARK, activeforeground="white",
                  font=("Segoe UI", 13, "bold"), relief="flat", bd=0, padx=22, pady=8,
                  cursor="hand2").pack(pady=(0, 10))

        # recommended use first: read + show the solution
        ttk.Button(right, text=t("btn_solve"), style="Big.TButton",
                   command=self.on_read_game).grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Label(right, text="✔  " + t("advice"), foreground="#1e7d32",
                  font=("Segoe UI", 9, "bold")).grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 8))
        bar = ttk.Frame(right)
        bar.grid(row=2, column=0, columnspan=2, sticky="ew")
        ttk.Button(bar, text=t("btn_open"), command=self.on_open).pack(side="left", expand=True, fill="x")
        ttk.Button(bar, text=t("btn_paste"), command=self.on_paste).pack(side="left", expand=True,
                                                                          fill="x", padx=(6, 0))

        ttk.Separator(right).grid(row=3, column=0, columnspan=2, sticky="ew", pady=10)
        self.play_btn = ttk.Button(right, command=self.on_play)
        self.play_btn.grid(row=4, column=0, sticky="ew")
        self.stop_btn = ttk.Button(right, text=t("btn_stop"), command=self.on_stop, state="disabled")
        self.stop_btn.grid(row=4, column=1, sticky="ew", padx=(6, 0))
        self._update_play_btn()

        opts = ttk.LabelFrame(right, text=t("settings"), padding=8)
        opts.grid(row=5, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Label(opts, text=t("speed")).grid(row=0, column=0, sticky="w")
        for i, key in enumerate(SPEEDS):
            ttk.Radiobutton(opts, text=t("speed_" + key), value=key,
                            variable=self.speed).grid(row=0, column=i + 1, sticky="w", padx=4)
        ttk.Label(opts, text=t("order")).grid(row=1, column=0, sticky="w", pady=(6, 0))
        for i, key in enumerate(ORDERS):
            ttk.Radiobutton(opts, text=t("order_" + key), value=key,
                            variable=self.order).grid(row=1, column=i + 1, sticky="w", padx=4, pady=(6, 0))
        ttk.Label(opts, foreground="#555", wraplength=320, justify="left",
                  text=t("ice_hint")).grid(row=2, column=0, columnspan=4, sticky="w", pady=(6, 0))
        ttk.Label(opts, text=t("language")).grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.lang_box = ttk.Combobox(opts, state="readonly", width=14, values=list(LANGUAGES.values()))
        self.lang_box.set(LANGUAGES[get_language()])
        self.lang_box.grid(row=3, column=1, columnspan=3, sticky="w", padx=4, pady=(8, 0))
        self.lang_box.bind("<<ComboboxSelected>>", self._on_language)

        ttk.Label(right, text=t("log_title")).grid(row=6, column=0, sticky="w")
        self.logbox = tk.Text(right, height=10, width=46, wrap="word", state="disabled",
                              font=("Segoe UI", 9), relief="flat", bg="#f6f7f9")
        self.logbox.grid(row=7, column=0, columnspan=2, sticky="nsew")
        right.rowconfigure(7, weight=1)
        right.columnconfigure(0, weight=3)
        right.columnconfigure(1, weight=1)
        self.status = ttk.Label(right, text=t("ready"), foreground=ACCENT, font=("Segoe UI", 10, "bold"),
                                wraplength=380, justify="left")
        self.status.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(right, text=t("disclaimer"), foreground="#888", font=("Segoe UI", 8),
                  wraplength=380, justify="left").grid(row=9, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def _update_play_btn(self):
        self.play_btn.configure(text=t("btn_play") if self.unlocked else t("btn_play_locked"))

    def _on_language(self, _ev=None):
        names = {v: k for k, v in LANGUAGES.items()}
        code = names.get(self.lang_box.get(), "en")
        if code == get_language():
            return
        set_language(code)
        self._save()
        old_log = self.logbox.get("1.0", "end-1c")
        busy = self.busy
        for w in self.root.winfo_children():
            w.destroy()
        self._build()
        if old_log:
            self.logbox.configure(state="normal")
            self.logbox.insert("end", old_log + "\n")
            self.logbox.configure(state="disabled")
        if busy:
            self.play_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
        self._redraw()

    # ------------------------------------------------------------ drawing
    def _redraw(self):
        cv = self.canvas
        cv.delete("all")
        S = 48
        irregular = self.regions != STANDARD_REGIONS
        bad = set(find_conflicts(self.digits, self.regions))
        for r in range(9):
            for c in range(9):
                x, y = c * S, r * S
                fill = REGION_COLOURS[self.regions[r][c]] if irregular else "white"
                if (r, c) in self.ice:
                    fill = "#bfeaf7"
                if (r, c) == self.selected:
                    fill = "#ffe98a"
                cv.create_rectangle(x, y, x + S, y + S, fill=fill, outline="#cfd4dc")
                d = self.digits[r][c]
                if d:
                    colour = "#d11" if (r, c) in bad else ("#000" if d == self.read_digits[r][c] else "#7a3cc2")
                    cv.create_text(x + S / 2, y + S / 2, text=str(d), font=("Segoe UI", 20, "bold"), fill=colour)
                elif self.solution:
                    cv.create_text(x + S / 2, y + S / 2, text=str(self.solution[r][c]),
                                   font=("Segoe UI", 18), fill=ACCENT)
                if (r, c) in self.ice and not d:
                    cv.create_text(x + 9, y + 10, text="❄", font=("Segoe UI", 9), fill="#1a8fb5")
        for r in range(9):          # thick lines between different boxes
            for c in range(9):
                x, y = c * S, r * S
                if c < 8 and self.regions[r][c] != self.regions[r][c + 1]:
                    cv.create_line(x + S, y, x + S, y + S, width=3, fill="#203a6b")
                if r < 8 and self.regions[r][c] != self.regions[r + 1][c]:
                    cv.create_line(x, y + S, x + S, y + S, width=3, fill="#203a6b")
        cv.create_rectangle(1, 1, 9 * S - 1, 9 * S - 1, width=3, outline="#203a6b")

    # -------------------------------------------------------------- edits
    def _on_click(self, ev):
        r, c = int(ev.y // 48), int(ev.x // 48)
        if 0 <= r < 9 and 0 <= c < 9:
            self.selected = (r, c)
            self.canvas.focus_set()
            self._redraw()

    def _on_key(self, ev):
        if self.busy or not self.selected or self.root.focus_get() is not self.canvas:
            return
        r, c = self.selected
        if ev.char in "123456789" and ev.char:
            self.digits[r][c] = int(ev.char)
        elif ev.char in ("0", " ") or ev.keysym in ("Delete", "BackSpace"):
            self.digits[r][c] = 0
        elif ev.keysym in ("Up", "Down", "Left", "Right"):
            dr, dc = {"Up": (-1, 0), "Down": (1, 0), "Left": (0, -1), "Right": (0, 1)}[ev.keysym]
            self.selected = ((r + dr) % 9, (c + dc) % 9)
            self._redraw()
            return
        else:
            return
        self._resolve(report=True)

    def _resolve(self, report=False):
        self.solution = None
        if find_conflicts(self.digits, self.regions):
            self.set_status(t("dupes"), error=True)
        else:
            self.solution = solve(self.digits, self.regions)
            if self.solution is None:
                self.set_status(t("no_solution"), error=True)
            elif count_solutions(self.digits, self.regions) > 1:
                self.set_status(t("multi"), error=True)
            elif report:
                self.set_status(t("solved"))
        self._redraw()
        return self.solution

    def _load_reading(self, rd):
        self.read_digits = [row[:] for row in rd.digits]
        self.digits = [row[:] for row in rd.digits]
        self.regions = rd.regions
        self.ice = set(rd.ice)
        self.selected = None
        kind = t("kind_ice") if self.ice else (
            t("kind_irregular") if self.regions != STANDARD_REGIONS else t("kind_classic"))
        how = t("how_pad") if rd.digit_method == "pad" else t("how_font")
        given = sum(1 for row in rd.digits for d in row if d)
        ice = t("ice_part", n=len(self.ice)) if self.ice else ""
        self.log(t("grid_read", kind=kind, how=how, n=given, ice=ice))
        ok = self._resolve()
        if ok:
            self.set_status(t("read_solved"))
        return ok

    # ----------------------------------------------------------- commands
    def on_open(self):
        path = filedialog.askopenfilename(title=t("open_title"),
                                          filetypes=[(t("images"), "*.png *.jpg *.jpeg *.bmp *.webp"),
                                                     (t("all_files"), "*.*")])
        if path:
            img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
            self._read_image(img)

    def on_paste(self):
        try:
            from PIL import ImageGrab
            im = ImageGrab.grabclipboard()
        except Exception as e:
            im = None
            self.log(t("clipboard_err", e=e))
        if isinstance(im, list) and im:
            img = cv2.imdecode(np.fromfile(im[0], np.uint8), cv2.IMREAD_COLOR)
        elif im is not None and not isinstance(im, list):
            img = cv2.cvtColor(np.asarray(im.convert("RGB")), cv2.COLOR_RGB2BGR)
        else:
            messagebox.showinfo(t("paste_title"), t("paste_none"))
            return
        self._read_image(img)

    def _read_image(self, img):
        if img is None:
            self.set_status(t("img_bad"), error=True)
            return
        try:
            self._load_reading(read_sudoku(img))
        except RuntimeError:
            self.set_status(t("img_nogrid"), error=True)

    def on_read_game(self):
        self._start(play_after=False)

    def on_play(self):
        if not self.unlocked:
            if self._ask_unlock():
                self.unlocked = True
                self._update_play_btn()
                self.log(t("unlocked"))
            return                      # unlocking never starts a game by itself
        self._start(play_after=True)

    def _ask_unlock(self) -> bool:
        """Warning to accept before automatic play is allowed (each launch)."""
        dlg = tk.Toplevel(self.root)
        dlg.title(t("lock_title"))
        dlg.transient(self.root)
        dlg.resizable(False, False)
        frame = ttk.Frame(dlg, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="⚠  " + t("lock_title"), font=("Segoe UI", 13, "bold"),
                  foreground="#b35c00").pack(anchor="w")
        ttk.Label(frame, text=t("lock_text"), wraplength=500, justify="left").pack(anchor="w", pady=(10, 12))
        agreed = tk.BooleanVar(value=False)
        result = {"ok": False}
        buttons = ttk.Frame(frame)

        def toggle():
            ok_btn.configure(state="normal" if agreed.get() else "disabled")

        def accept():
            result["ok"] = True
            dlg.destroy()

        ttk.Checkbutton(frame, text=t("lock_check"), variable=agreed, command=toggle).pack(anchor="w")
        buttons.pack(anchor="e", pady=(14, 0))
        ttk.Button(buttons, text=t("lock_cancel"), command=dlg.destroy).pack(side="right")
        ok_btn = ttk.Button(buttons, text=t("lock_ok"), command=accept, state="disabled")
        ok_btn.pack(side="right", padx=(0, 6))
        dlg.bind("<Escape>", lambda _e: dlg.destroy())
        dlg.update_idletasks()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - dlg.winfo_width()) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - dlg.winfo_height()) // 3)
        dlg.geometry(f"+{x}+{y}")
        dlg.grab_set()
        self.root.wait_window(dlg)
        return result["ok"]

    def on_stop(self):
        self.stop_flag.set()

    def _start(self, play_after):
        if self.busy:
            return
        if not IS_WINDOWS:
            messagebox.showinfo(t("win_only_title"), t("win_only"))
            return
        if find_game_window() is None:
            messagebox.showwarning(t("game_missing_title"), t("game_missing"))
            return
        self.busy = True
        self.stop_flag.clear()
        self.play_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        fixes = {(r, c): self.digits[r][c] for r in range(9) for c in range(9)
                 if self.digits[r][c] != self.read_digits[r][c]} if play_after else {}
        # Bring the game forward NOW, while this window still owns the
        # foreground (Windows refuses it to a minimised app), then step aside.
        win = find_game_window()
        if win:
            try:
                bring_to_front(win[0])
            except Exception:
                pass
        self.root.iconify()            # never capture our own window over the game
        threading.Thread(target=self._worker, args=(play_after, fixes, SPEEDS[self.speed.get()],
                                                    self.order.get()), daemon=True).start()

    # -------------------------------------------------------- background
    def _worker(self, play_after, fixes, delay, order):
        post = self.events.put

        def done(msg, ok):
            post(("done", (msg, ok)))

        try:
            post(("status", t("reading")))
            time.sleep(0.3)                          # our window finishes minimising
            cap, rd = read_game(lambda: capture_game(activate=True), attempts=12, wait=1.0)
            post(("log", t("capture_log", w=cap.image.shape[1], h=cap.image.shape[0], o=cap.origin)))
            if rd is None:
                return done(t("no_grid_game", path=save_debug(cap.image)), False)
            for (r, c), d in fixes.items():          # the user's corrections win
                rd.digits[r][c] = d
            post(("reading", rd))
            sol = solve(rd.digits, rd.regions)
            if sol is None:
                return done(t("unsolved"), False)
            if count_solutions(rd.digits, rd.regions) > 1:
                return done(t("doubtful", path=save_debug(cap.image)), False)
            if play_after and rd.pad is None:
                return done(t("no_pad"), False)
            if not play_after:
                return done(t("read_only_done"), True)
            post(("status", t("playing")))
            win = find_game_window()
            clicker = MouseClicker(win[0] if win else None)
            res = play(lambda: capture_game(activate=False), clicker, sol, rd.regions, delay=delay,
                       order=order, log=lambda m: post(("log", m)),
                       should_stop=lambda: self.stop_flag.is_set() or escape_pressed(),
                       on_error=lambda img, what: post(("log", t("err_capture", what=what,
                                                                 path=save_debug(img, "SudokuAuto-erreur.png")))))
            done(t("done_moves", msg=res.message, n=res.moves), res.finished)
        except GameCovered as e:
            done(t("covered", e=e), False)
        except Exception as e:  # pyautogui fail-safe, etc.
            done(t("crash", e=f"{e.__class__.__name__} {e}"), False)

    def _poll(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "status":
                    self.set_status(payload)
                elif kind == "log":
                    self.log(payload)
                elif kind == "reading":
                    self._load_reading(payload)
                elif kind == "done":
                    msg, ok = payload
                    self.busy = False
                    self.play_btn.configure(state="normal")
                    self.stop_btn.configure(state="disabled")
                    self.root.deiconify()
                    self.root.lift()
                    self.log(msg)
                    self.set_status(msg, error=not ok)
                    if ok and not self._thanked:
                        self._thanked = True
                        self.log(t("thanks"))
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def on_kofi(self):
        webbrowser.open(KOFI_URL)

    # -------------------------------------------------------------- utils
    def log(self, msg):
        self.logbox.configure(state="normal")
        self.logbox.insert("end", time.strftime("%H:%M:%S  ") + msg + "\n")
        self.logbox.see("end")
        self.logbox.configure(state="disabled")

    def set_status(self, msg, error=False):
        self.status.configure(text=msg, foreground="#c0392b" if error else ACCENT)


def main():
    enable_dpi_awareness()
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", root.winfo_fpixels("1i") / 72.0)
    except tk.TclError:
        pass
    App(root)
    # train the digit reader while the user gets the game ready
    from .vision import _knn
    threading.Thread(target=_knn, daemon=True).start()
    root.mainloop()
