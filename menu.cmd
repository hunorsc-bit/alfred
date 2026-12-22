@echo off
chcp 65001 >nul
setlocal
cd /d "%TEMP%"
:menu
cls
echo ==============================================
echo   Alfred 10.00 (win-10.00)
echo ==============================================
echo   1  Tailscale telepitese + bejelentkezes (egyszer)
echo   T  TELJES TESZT egy lepesben (tesztek + onellenorzes + ellenorzes + kezi lista)
echo   2  Tesztek futtatasa (Python + mag)
echo   3  Rendszerellenorzes (--check)
echo   O  Onellenorzes: minden eszkoz, ugynok es kommunikacio (homokozoban)
echo   4  Helyi inditas (ezen a gepen, Edge ablak)
echo   P  TELEFON CSATLAKOZTATASA egy lepesben (Tailscale + HTTPS + PIN)
echo   5  Telefon: HTTPS (Tailscale Serve)
echo   6  Telefon: HTTP + PIN (egyszerubb, ha az 5 nem megy)
echo   7  Ollama: integralt GPU bekapcsolasa
echo   8  Tailscale allapot
echo   9  Hang telepitese (whisper.cpp + Piper + ffmpeg, ellenorzott letoltes)
echo   H  Inditas a hatterben (talca, ablak nelkul) - Ctrl+Alt+A nyitja
echo   U  Frissito frissitese (1.10: tavtelepites + visszaallas)
echo   D  Diagnosztikai csomag (adat es titok nelkul, az Asztalra)
echo   B  Biztonsagos mod (csak olvasas, hibakereseshez)
echo   X  Eltavolitas (parancsikonok; az adatokat csak kulon megerositessel)
echo   K  Kiwix telepitese (offline tudasbazis, ellenorzott letoltes)
echo   S  Telepito keszitese (Alfred-Setup.exe, Inno Setup)
echo   C  Steve kodmodelljenek telepitese (qwen2.5-coder, Ollama)
echo   E  Tudastar: beagyazo modell (bge-m3, Ollama) - szemantikus kereses
echo   V  Kepmodell (qwen2.5vl, Ollama) - kep leirasa
echo   I  Csak az Alfred induljon a Windows-zal (a tobbi kikapcsolva, visszaallithato)
echo   J  Inditasi lista visszaallitasa (amit az I kikapcsolt)
echo   R  Visszaallitas pendrive-mentesbol (titkositott, jelszoval)
echo   A  ELSO INDITAS egy lepesben: Python - Ollama - modell - iGPU - elso kerdes + ellenorzes
echo   0  Kilepes
echo.
set /p v=Valasztas: 
if "%v%"=="1" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Telepites
if /i "%v%"=="T" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TeljesTeszt
if "%v%"=="2" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Tesztek
if /i "%v%"=="O" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Onellenorzes
if "%v%"=="3" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Ellenorzes
if "%v%"=="4" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Helyi
if /i "%v%"=="P" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TelefonKapcsolat
if "%v%"=="5" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TelefonServe
if "%v%"=="6" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Telefon
if "%v%"=="7" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod OllamaIGPU
if "%v%"=="8" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TailscaleAllapot
if "%v%"=="9" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Hang
if /i "%v%"=="H" start "" wscript.exe "%~dp0inditas-alfred.vbs"
if /i "%v%"=="U" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod FrissitoFrissites
if /i "%v%"=="D" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Diagnosztika
if /i "%v%"=="B" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Biztonsagos
if /i "%v%"=="X" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Eltavolitas
if /i "%v%"=="K" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Kiwix
if /i "%v%"=="S" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Telepito
if /i "%v%"=="C" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Kodmodell
if /i "%v%"=="E" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Beagyazo
if /i "%v%"=="V" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Kepmodell
if /i "%v%"=="I" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Indulas
if /i "%v%"=="J" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod IndulasVissza
if /i "%v%"=="A" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod EgyUt
if /i "%v%"=="R" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod Visszaallitas
if "%v%"=="0" goto :eof
echo.
pause
goto menu
