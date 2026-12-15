@echo off
setlocal DisableDelayedExpansion
title Crystal - Windows Cursors
if /i "%~1"=="--check" goto check
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install.ps1"
if errorlevel 1 (
    echo Extract the whole ZIP before running Install.cmd.
    pause
    exit /b 1
)
start "" "%SystemRoot%\System32\control.exe" main.cpl,,1
exit /b 0
:check
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install.ps1" -CheckOnly
exit /b %errorlevel%
