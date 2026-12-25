# Alfréd telepítése a bejelentkezett felhasználónak. Rendszergazdai jog nem kell.
# -Proba: kérdés és külső letöltés nélkül, csak a program másolása és ellenőrzése.
# -Frissites: kérdés és letöltés nélkül lecseréli a programot erre a változatra, és újraindítja. A szokásos frissítés az alkalmazásból megy (frissit.ps1).
param([switch]$Proba, [switch]$Frissites, [string]$Cel = (Join-Path $env:LOCALAPPDATA 'Programs\AlfredMag'))
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
$Port = 8790
$Modell = 'qwen3.5:4b'
$Forras = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'kozos.ps1')

function Lepes([string]$szoveg) { Write-Host "`n$szoveg" -ForegroundColor Cyan }

function Igen([string]$kerdes) {
    if ($Proba -or $Frissites) { return $false }
    return (Read-Host "$kerdes (i/n)") -match '^\s*i'
}

Lepes '0. Régi Alfréd'
$regiNyom = @('C:\Alfred', (Join-Path $env:APPDATA 'Alfred'), (Join-Path $env:LOCALAPPDATA 'Alfred')) | Where-Object { Test-Path $_ }
if (-not $regiNyom) { Write-Host 'Nincs régi Alfréd ezen a gépen.' }
elseif ($Proba -or $Frissites) { & (Join-Path $PSScriptRoot 'regi-torles.ps1') -Proba }
elseif (Igen 'Megvan a régi Alfréd (C:\Alfred). Eltávolítsam? Előtte a régi adatairól mentés készül a Dokumentumokba.') {
    & (Join-Path $PSScriptRoot 'regi-torles.ps1') -Igen
} else { Write-Host 'A régi Alfréd marad. Később a regi-torles.cmd távolítja el.' }

Lepes '1. Python'
$Python = Python-Keres
if (-not $Python -and -not $Proba -and -not $Frissites) {
    Winget-Telepit 'Python.Python.3.13' 'Python'
    $Python = Python-Keres
}
if (-not $Python) { throw 'Python 3.11 vagy újabb kell. Telepítsd innen: https://www.python.org/downloads/, és indítsd újra a telepítőt.' }
Write-Host "Rendben: $Python"

Lepes '2. Alfréd'
if (Test-Path (Join-Path $Cel 'alfred')) {
    Push-Location $Cel
    try {
        & $Python -m alfred --leallit
        if ($LASTEXITCODE -ne 0) { throw 'A futó Alfréd nem állt le. Zárd be a Feladatkezelőben (pythonw.exe), és próbáld újra.' }
        & $Python -m alfred --mentes
    } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw 'A mostani adatról nem sikerült mentést készíteni, ezért nem frissítek.' }
    Remove-Item (Join-Path $Cel 'alfred') -Recurse -Force
}
New-Item -ItemType Directory -Force $Cel | Out-Null
Copy-Item (Join-Path $Forras 'alfred') $Cel -Recurse -Force
Copy-Item (Join-Path $PSScriptRoot 'eltavolit.ps1') $Cel -Force
# a frissítő és a visszaállás szkriptje a program mellett is ott van
New-Item -ItemType Directory -Force (Join-Path $Cel 'windows') | Out-Null
foreach ($f in 'frissit.ps1', 'eltavolit.ps1', 'regi-torles.ps1') { Copy-Item (Join-Path $PSScriptRoot $f) (Join-Path $Cel 'windows') -Force }
Push-Location $Cel
try { & $Python -m alfred --verzio } finally { Pop-Location }
if ($LASTEXITCODE -ne 0) { throw 'Alfréd nem indul el.' }
Write-Host "A program helye: $Cel"
if ($Proba) { Write-Host 'Próba kész.'; exit 0 }

Lepes '3. Automatikus indulás'
$Pythonw = Join-Path (Split-Path $Python) 'pythonw.exe'
if (-not (Test-Path $Pythonw)) { $Pythonw = $Python }
$hej = New-Object -ComObject WScript.Shell
$parancsikonok = @{
    (Join-Path ([Environment]::GetFolderPath('Startup')) 'Alfréd.lnk')  = '-m alfred --felugyelt'
    (Join-Path ([Environment]::GetFolderPath('Programs')) 'Alfréd.lnk') = '-m alfred --felugyelt --megnyit'
}
foreach ($ut in $parancsikonok.Keys) {
    $ikon = $hej.CreateShortcut($ut)
    $ikon.TargetPath = $Pythonw
    $ikon.Arguments = $parancsikonok[$ut]
    $ikon.WorkingDirectory = $Cel
    $ikon.Save()
}
Write-Host 'Bejelentkezéskor magától elindul. A Start menüben is ott van.'

if (-not $Frissites) {
Lepes '4. Helyi modell (Ollama)'
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    if (Igen 'Telepítsem az Ollamát? Ez fut internet nélkül is.') { Winget-Telepit 'Ollama.Ollama' 'Ollama' }
}
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    $megvan = (& ollama list 2>$null | Out-String) -match [regex]::Escape($Modell)
    if (-not $megvan -and (Igen "Letöltsem a $Modell modellt? Kb. 3,4 GB.")) { & ollama pull $Modell }
}

Lepes '5. Magyar hang'
if (Igen 'Letöltsem a magyar beszédfelismerőt? Kb. 270 MB. A gépen fut, a hangod nem megy ki.') {
    Push-Location $Cel
    try { & $Python -m alfred --hang gyors } finally { Pop-Location }
}

Lepes '6. Claude'
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    if (Igen 'Telepítsem a Claude Code-ot? Ehhez Pro vagy nagyobb Claude-előfizetés kell.') { Winget-Telepit 'Anthropic.ClaudeCode' 'Claude Code' }
}
if (Get-Command claude -ErrorAction SilentlyContinue) {
    Write-Host 'Ha még nem léptél be: írd be egy új ablakba, hogy claude, és kövesd a böngészőt.'
}
}

Lepes '7. Indítás'
Start-Process $Pythonw -ArgumentList '-m', 'alfred', '--felugyelt', '--megnyit' -WorkingDirectory $Cel
Write-Host "A böngészőben megnyílik: http://localhost:$Port. Ott add meg az első PIN-t."
if ($Frissites) { Write-Host "`nKész, az új változat fut." -ForegroundColor Green; exit 0 }

Lepes '8. Telefon (Tailscale)'
if (Get-Command tailscale -ErrorAction SilentlyContinue) {
    if (Igen 'Elérhető legyen Alfréd az iPhone-odról, a saját Tailscale-hálózatodon belül?') {
        & tailscale serve --bg $Port
        & tailscale serve status
        Write-Host 'Az itt látható https címet nyisd meg az iPhone-on, a Safariban, és add a Főképernyőhöz.'
    }
} else {
    Write-Host 'A Tailscale nincs telepítve. Telepítés: https://tailscale.com/download/windows, utána futtasd újra ezt a telepítőt.'
}
Write-Host "`nKész." -ForegroundColor Green
