@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0frissites.ps1" %*
echo.
if "%ALFRED_NOPAUSE%"=="" pause
