@echo off
rem Windows: double-click to start. Close the window or press Ctrl+C to stop.
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 9))"
if errorlevel 1 (
  echo Python 3.9 or newer is needed. Install it from https://www.python.org/downloads/ and try again.
  pause
  exit /b 1
)
%PY% app.py
if errorlevel 1 pause
