@echo off
rem Alfred - pendrive-os telepites: a telepito SHA-256 ellenorzese, csak egyezes eseten indul (5.0, W4.4)
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "EXE="
for %%F in (Alfred-Setup-*.exe) do set "EXE=%%F"
if not defined EXE (echo Nincs Alfred-Setup-*.exe ebben a mappaban. & pause & exit /b 1)
if not exist "%EXE%.sha256" (echo Hianyzik a %EXE%.sha256 - nem inditom. & pause & exit /b 1)
set /p WANT=<"%EXE%.sha256"
for /f "tokens=1" %%H in ("%WANT%") do set "WANT=%%H"
set "GOT="
for /f "tokens=* delims=" %%L in ('certutil -hashfile "%EXE%" SHA256 ^| findstr /v ":"') do if not defined GOT set "GOT=%%L"
set "GOT=%GOT: =%"
if /i not "%GOT%"=="%WANT%" (echo ELTERES: a telepito serult vagy modositott - NEM inditom. & pause & exit /b 1)
echo Ellenorzes rendben (SHA-256 egyezik): %EXE%
if exist "%~dp0ollama-modellek\manifests" (
  echo A pendrive-on helyi modellek is vannak. Bemasolom oket a felhasznaloi Ollama-mappaba ^(meglevo fajlt nem irok felul^).
  robocopy "%~dp0ollama-modellek" "%USERPROFILE%\.ollama\models" /E /XC /XN /XO /NFL /NDL /NJH /NJS >nul
)
start "" "%EXE%"
