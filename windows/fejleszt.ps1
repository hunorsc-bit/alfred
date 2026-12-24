# Fejlesztői kapcsolat: elindítja a Claude Code-ot Alfréd saját, külön másolatán.
# Első alkalommal előkészíti a másolatot (Git, letöltés a GitHubról). A Claude Code a módosításokhoz tőled kér engedélyt.
param([switch]$Proba)
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
$Itt = Split-Path -Parent $PSScriptRoot
$Tarolo = 'https://github.com/hunorsc-bit/alfred'
$Masolat = Join-Path $env:USERPROFILE 'Alfred-fejlesztes'
. (Join-Path $PSScriptRoot 'kozos.ps1')

function Lepes([string]$szoveg) { Write-Host "`n$szoveg" -ForegroundColor Cyan }

$Python = Python-Keres
if (-not $Python) { throw 'Előbb telepítsd Alfrédot a telepites.cmd fájllal.' }

if (-not (Test-Path (Join-Path $Itt '.git'))) {
    Lepes 'Fejlesztői másolat'
    if (-not (Test-Path (Join-Path $Masolat '.git'))) {
        if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
            if ((Read-Host 'A fejlesztéshez a Git nevű program kell. Telepítsem? (i/n)') -notmatch '^\s*i') { throw 'Git nélkül nem tudom előkészíteni.' }
            Winget-Telepit 'Git.Git' 'Git'
        }
        if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'A Git még nem látszik. Zárd be ezt az ablakot, és indítsd el újra a fejlesztes.cmd fájlt.' }
        & git clone --branch uj-alfred $Tarolo $Masolat
        if ($LASTEXITCODE -ne 0) { throw 'Nem sikerült letölteni a másolatot a GitHubról.' }
    }
    Write-Host "A fejlesztői másolat helye: $Masolat"
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Masolat 'windows\fejleszt.ps1')
    exit $LASTEXITCODE
}

Push-Location $Itt
try {
    # Alfréd innen tudja, hol a másolat, és ide írja a kéréseket.
    $Eles = if ($env:ALFRED_ADAT) { $env:ALFRED_ADAT } else { Join-Path $env:LOCALAPPDATA 'AlfredMag' }
    & $Python -m alfred --fejleszto-mappa $Itt
    # A fejlesztés alatti próbafuttatás külön adatmappát és másik portot kap, így az éles adataidhoz nem nyúl.
    $ProbaAdat = Join-Path $Itt '.proba-adat'
    New-Item -ItemType Directory -Force $ProbaAdat | Out-Null
    if (-not (Test-Path (Join-Path $ProbaAdat 'beallitas.json'))) { [IO.File]::WriteAllText((Join-Path $ProbaAdat 'beallitas.json'), '{"port": 8791}') }
    $env:ALFRED_KERESEK = $Eles
    $env:ALFRED_ADAT = $ProbaAdat
    Lepes 'Amit Alfrédtól kértél'
    & $Python -m alfred --keresek
    if ($Proba) { Write-Host 'Próba kész.'; exit 0 }

    if (-not (Get-Command claude -ErrorAction SilentlyContinue)) { throw 'A Claude Code nincs telepítve. Indítsd el újra a telepites.cmd fájlt, és mondj igent rá.' }
    if (-not (& git status --porcelain)) { & git pull --ff-only }
    Lepes 'Claude Code'
    Write-Host 'Első alkalommal két kérdést tehet fel: megbízol-e ebben a mappában, és bekapcsolod-e a távoli elérést. Ha szeretnéd, mindkettőre y a válasz.'
    Write-Host 'Utána a telefonodon a Claude alkalmazás Code részében látod, „Alfréd fejlesztése” néven. Írd be ott: Nézd meg a fejlesztési kéréseket.'
    Write-Host 'Ezt az ablakot hagyd nyitva, amíg dolgoztok. Bezárni a Ctrl+C-vel lehet.'
    & claude remote-control --name 'Alfréd fejlesztése' --permission-mode default
} finally { Pop-Location }
