@echo off
REM Double-click this file to manually open all currently-open lotteries.
REM Already-entered performances are skipped (see state/opened.jsonl).
REM
REM Pass --force to re-prefill performances already in the state log.
REM Pass --ignore-window to bypass the "is the lottery open right now?" check.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run.ps1" %*
echo.
echo --- Done. Press any key to close. ---
pause >nul
