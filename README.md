# Sudoku Auto — a solver for Microsoft Sudoku

[![Release](https://img.shields.io/github/v/release/dckiller51/sudoku-auto?label=version)](https://github.com/dckiller51/sudoku-auto/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/dckiller51/sudoku-auto/total?label=downloads&color=brightgreen)](https://github.com/dckiller51/sudoku-auto/releases)
[![Build](https://github.com/dckiller51/sudoku-auto/actions/workflows/build.yml/badge.svg)](https://github.com/dckiller51/sudoku-auto/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/github/license/dckiller51/sudoku-auto)](LICENSE)
![Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)
![Languages](https://img.shields.io/badge/languages-EN%20%7C%20FR%20%7C%20ES%20%7C%20DE-blueviolet)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/dckiller)

[Français](README.fr.md)

Sudoku Auto reads the grid shown in **Microsoft Sudoku** (Windows) and shows you
its solution. It also reads any picture or screenshot of a Sudoku. An optional,
locked mode can fill the grid in the game for you.

![Sudoku Auto](docs/screenshot.png)

It handles **every mode and theme** of the game, tested on the real game:

| | |
|---|---|
| Classic, 6 levels (up to Grandmaster) | ✅ |
| Irregular (free-shaped boxes) | ✅ boxes detected automatically |
| Ice Breaker | ✅ breaks the ice in as few moves as possible |
| Simple, Mosaic and Black & white themes | ✅ |
| Symbols theme (icons instead of digits) | ✅ recognised thanks to the game's own pad |

The app is available in **English, French, Spanish and German** (chosen from
your Windows language, changeable in *Settings*).

## ⚠️ Recommended use

**The best way to use Sudoku Auto is to show the solution and play yourself**
(when you are stuck, to check a grid, to learn).

Automatic play is **locked** by default. To unlock it you must read and accept
a warning, at every launch:

- do **not** use automatic play for daily challenges, leaderboards, events or
  Xbox achievements: it may be considered cheating and break
  [Microsoft's terms of use](https://www.microsoft.com/servicesagreement);
- you use it **at your own risk**; the author accepts no liability, in
  particular if your account is restricted.

## Usage

1. Download **SudokuAuto.exe** from the *Releases* page and run it (nothing to
   install).
2. Open **Microsoft Sudoku** and start a game.
3. Click **🔍 Read the game and show the solution**.

Other buttons:

- **Open an image… / Paste an image**: solves a photo or a screenshot
  (Windows + Shift + S, then "Paste an image").
- If a digit is misread (shown in red when it creates a duplicate), click the
  cell in the app's grid and type the right digit.
- **🔒 Play automatically…**: after accepting the warning, the app minimises
  itself, reads the grid and plays move by move. **Press Esc to stop** (or move
  the mouse into a screen corner).

Settings: **Speed** (Normal by default; Careful if the game misses inputs),
**Fill first** rows / columns / boxes, **Language**.

> Windows SmartScreen may warn on the first launch of an unsigned .exe:
> "More info" → "Run anyway". The source code is public and the exe is built by
> GitHub Actions from it.

## How it works

- **Reading**: the grid is located in the game window, then every cell is
  compared with the 9 buttons of the game's pad (same font, same symbols,
  whatever the theme). A second reader, trained on Windows fonts, double-checks
  and reads images that have no pad.
- **Irregular boxes**: found from the thick borders (or the colours).
- **Solving**: Knuth's Algorithm X (exact cover), like the original project
  [mchung94/sudoku-solver](https://github.com/mchung94/sudoku-solver).
- **Automatic play**: for each move, a click on the cell, then the digit typed
  on the **numeric keypad** (works on AZERTY and QWERTY). The screen is read
  again before and after every move; the whole board is compared with the
  solution and the app stops at the first difference. No click is sent if
  another window covers the game.
- **Ice Breaker**: a correct digit sends a shockwave along **its row and
  column**; every move is chosen to hit as much ice as possible.

## Support the project

Sudoku Auto is free. If it helps you, you can buy me a coffee — any amount you
like — on Ko-fi: **https://ko-fi.com/dckiller** ☕

## Building the exe

- **On Windows**: install Python 3.10+ (python.org or Microsoft Store), then
  double-click `build.bat` → `dist\SudokuAuto.exe`.
- **On GitHub**: the workflow `.github/workflows/build.yml` builds the exe on
  every push (*Actions* tab) and attaches it to a *Release* for every `v*` tag
  (e.g. `git tag v1.1.1 && git push --tags`).
- **Without the exe**: `Lancer sans exe.bat` (Python required).

## Development

```
pip install -r requirements.txt pytest
python -m pytest tests          # ~8 min
python -m sudoku_auto           # starts the app
```

The tests use real captures of Microsoft Sudoku (`tests/data/`) in every mode
and theme, generated grids, and full games against a simulator of the game
(`tests/simulator.py`).

**Translations**: every message is in `sudoku_auto/i18n.py`. To add a language,
copy the `"en"` block, translate the values (keep the `{placeholders}`) and add
it to `LANGUAGES`.

## Disclaimer

Independent project, **not affiliated with, endorsed or sponsored by
Microsoft**. "Microsoft Sudoku" and "Xbox" are trademarks of Microsoft
Corporation, used here only to say which game the app is compatible with.

MIT License — see [LICENSE](LICENSE).
