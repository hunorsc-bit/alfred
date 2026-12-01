@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
:menu
cls
echo ==============================================
echo   Alfred - Windows-elozetes win-2.03
echo ==============================================
echo   1  Tailscale telepitese + bejelentkezes (egyszer)
echo   2  Tesztek futtatasa (Python + mag)
echo   3  Rendszerellenorzes (--check)
echo   4  Helyi inditas (ezen a gepen, Edge ablak)
echo   5  Telefon: HTTPS (Tailscale Serve)
echo   6  Telefon: HTTP + PIN (egyszerubb, ha az 5 nem megy)
echo   7  Ollama: integralt GPU bekapcsolasa
echo   8  Tailscale allapot
echo   9  Hang telepitese (whisper.cpp + Piper, ellenorzott letoltes)
echo   0  Kilepes
echo.
set /p v=Valasztas: 
if "%v%"=="1" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Telepites
if "%v%"=="2" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Tesztek
if "%v%"=="3" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Ellenorzes
if "%v%"=="4" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Helyi
if "%v%"=="5" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TelefonServe
if "%v%"=="6" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Telefon
if "%v%"=="7" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod OllamaIGPU
if "%v%"=="8" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TailscaleAllapot
if "%v%"=="9" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Hang
if "%v%"=="0" goto :eof
echo.
pause
goto menu
