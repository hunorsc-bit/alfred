@echo off
chcp 65001 >nul
setlocal
rem M1.2: Alfred hordozhato inditasa (pendriverol, telepites nelkul). Adat: MEGHAJTO:\Alfred\data, modellek: MEGHAJTO:\Alfred\modellek
set "D=%~dp0"
if not exist "%D%hordozhato.flag" echo hordozhato mod> "%D%hordozhato.flag"
powershell -NoProfile -ExecutionPolicy Bypass -File "%D%alfred-win.ps1" -Mod Hordozhato
endlocal
