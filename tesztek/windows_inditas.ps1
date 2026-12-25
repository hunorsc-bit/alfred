# A telepítő valódi próbája a GitHub Windows-gépén: indítás, futó változat cseréje, fejlesztői indító, eltávolítás.
# A saját gépeden ne futtasd: a végén eltávolítja a programot.
$ErrorActionPreference = 'Stop'
if (-not $env:GITHUB_ACTIONS) { throw 'Ez a próba csak a GitHubon fut.' }
$Windows = Join-Path (Split-Path $PSScriptRoot) 'windows'
$Adat = Join-Path $env:LOCALAPPDATA 'AlfredMag'

function Varj-Ra([string]$mire) {
    foreach ($i in 1..30) {
        Start-Sleep 1
        try { return Invoke-RestMethod http://localhost:8790/api/en } catch { }
    }
    Get-Content (Join-Path $Adat 'alfred.log') -ErrorAction SilentlyContinue
    throw "Nem érhető el: $mire"
}

& (Join-Path $Windows 'telepit.ps1') -Frissites
Write-Host "Fut: $((Varj-Ra 'első indítás').verzio)"
foreach ($hely in 'Startup', 'Programs') {
    if (-not (Test-Path (Join-Path ([Environment]::GetFolderPath($hely)) 'Alfréd.lnk'))) { throw "Hiányzik a parancsikon: $hely" }
}
& (Join-Path $Windows 'telepit.ps1') -Frissites
Write-Host "Csere után is fut: $((Varj-Ra 'csere').verzio)"
if (-not (Get-ChildItem (Join-Path $Adat 'mentesek'))) { throw 'A csere előtt nem készült mentés.' }

# Valódi frissítés a frissit.ps1-gyel: egy jó új változat, majd egy olyan, amelyik átalakítja az adattárat, de nem indul el.
$Python = (Get-Command python).Source
$Cel = Join-Path $env:LOCALAPPDATA 'Programs\AlfredMag'
function Uj-Csomag([string]$v) {
    $m = Join-Path $env:RUNNER_TEMP "uj-$v"
    New-Item -ItemType Directory -Force $m | Out-Null
    Copy-Item (Join-Path (Split-Path $Windows) 'alfred') $m -Recurse -Force
    Copy-Item $Windows $m -Recurse -Force
    Csere-Benne (Join-Path $m 'alfred\__init__.py') '__version__ = "[^"]+"' "__version__ = `"$v`""
    return $m
}
function Csere-Benne([string]$fajl, [string]$mit, [string]$mire) {
    $elotte = [IO.File]::ReadAllText($fajl); $utana = [regex]::Replace($elotte, $mit, $mire)
    if ($elotte -eq $utana) { throw "A próba nem tudta átírni: $fajl" }
    [IO.File]::WriteAllText($fajl, $utana)
}
$most = (Varj-Ra 'frissítés előtt').verzio
$jo = Uj-Csomag '9.0.0'
& (Join-Path $Windows 'frissit.ps1') -Cel $Cel -Python $Python -Adat $Adat -Regi $most -Uj $jo -Verzio '9.0.0'
if ((Varj-Ra 'frissítés után').verzio -ne '9.0.0') { throw 'A frissítés nem cserélte le a futó programot.' }
Write-Host "Frissült: $most -> 9.0.0"
$rossz = Uj-Csomag '9.1.0'
Csere-Benne (Join-Path $rossz 'alfred\tar.py') '(?m)^KEZDOLANC' "SEMAK.append('CREATE TABLE uj_szerkezet (x);')`nKEZDOLANC"
Csere-Benne (Join-Path $rossz 'alfred\szerver.py') '(?m)^        self\.mag, self\.belepes = ' "        raise RuntimeError('szándékos hiba')`n        self.mag, self.belepes = "
& (Join-Path $Windows 'frissit.ps1') -Cel $Cel -Python $Python -Adat $Adat -Regi '9.0.0' -Uj $rossz -Verzio '9.1.0'
Get-Content (Join-Path $Adat 'frissites\frissit.log') -Encoding UTF8 | Write-Host
if ((Varj-Ra 'visszaállás után').verzio -ne '9.0.0') { throw 'A hibás változat után nem állt vissza a működő.' }
Write-Host 'A hibás változat után a működő fut tovább, az adataival együtt.'

& (Join-Path $Windows 'fejleszt.ps1') -Proba
if (-not (Test-Path (Join-Path $Adat 'fejlesztes\mappa.txt'))) { throw 'Alfréd nem tudja, hol a fejlesztői másolat.' }
$env:ALFRED_ADAT = $null

& (Join-Path $Windows 'eltavolit.ps1')
Start-Sleep 2
try { Invoke-RestMethod http://localhost:8790/api/en | Out-Null; $fut = $true } catch { $fut = $false }
if ($fut) { throw 'Eltávolítás után is fut.' }
if (-not (Test-Path (Join-Path $Adat 'alfred.db'))) { throw 'Az adatok nem maradtak meg.' }
Write-Host 'Minden rendben.'
