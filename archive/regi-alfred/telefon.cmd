@echo off
rem Alfred - TELEFON CSATLAKOZTATASA egy lepesben: Tailscale -> HTTPS (Serve) -> Alfred -> friss PIN + iPhone-lepesek.
rem Az Asztal "Alfred - telefon" ikonja ezt inditja (menu P ugyanez).
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TelefonKapcsolat
echo.
pause
