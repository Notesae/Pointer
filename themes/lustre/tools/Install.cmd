@echo off
setlocal DisableDelayedExpansion
title Lustre - Windows Cursors
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install.ps1"
if errorlevel 1 (
    echo Extract the whole ZIP before running Install.cmd.
    pause
    exit /b 1
)
start "" "%SystemRoot%\System32\control.exe" main.cpl,,1
