@echo off
rem Alfred - TELJES TESZT egy paranccsal: tesztcsomag + onellenorzes + rendszerellenorzes + a TESZTKARTYA kezi pontjai.
rem Hasznalat cmd-ben:  C:\Alfred\teszt.cmd     (a jelentes: jelentes-alfred-win-teljes-teszt.txt + vagolap)
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0alfred-win.ps1" -Mod TeljesTeszt
set kod=%errorlevel%
echo.
pause
exit /b %kod%
