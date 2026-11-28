@echo off
rem Fabrique dist\SudokuAuto.exe (Windows 10/11, Python 3.10+ requis).
rem Python : https://www.python.org/downloads/ ou "Python 3.12" dans le Microsoft Store.
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% -m venv .venv || goto :error
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip || goto :error
python -m pip install -r requirements.txt pyinstaller || goto :error
pyinstaller --noconfirm --clean --onefile --windowed --name SudokuAuto ^
  --icon assets\sudoku.ico --collect-submodules sudoku_auto SudokuAuto.pyw || goto :error
echo.
echo  OK : dist\SudokuAuto.exe
pause
exit /b 0
:error
echo.
echo  Echec de la fabrication (voir les messages ci-dessus).
pause
exit /b 1
