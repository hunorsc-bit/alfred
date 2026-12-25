# A telepítő valódi próbája a GitHub Windows-gépén: indítás, futó változat cseréje, fejlesztői indító, eltávolítás.
# A saját gépeden ne futtasd: a végén eltávolítja a programot.
$ErrorActionPreference = 'Stop'
if (-not $env:GITHUB_ACTIONS) { throw 'Ez a próba csak a GitHubon fut.' }
$Adat = Join-Path $env:LOCALAPPDATA 'AlfredMag'

function Varj-Ra([string]$mire) {
    foreach ($i in 1..30) {
        Start-Sleep 1
        try { return Invoke-RestMethod http://localhost:8790/api/en } catch { }
    }
    Get-Content (Join-Path $Adat 'alfred.log') -ErrorAction SilentlyContinue
    throw "Nem érhető el: $mire"
}

& (Join-Path $PSScriptRoot 'telepit.ps1') -Frissites
Write-Host "Fut: $((Varj-Ra 'első indítás').verzio)"
foreach ($hely in 'Startup', 'Programs') {
    if (-not (Test-Path (Join-Path ([Environment]::GetFolderPath($hely)) 'Alfréd.lnk'))) { throw "Hiányzik a parancsikon: $hely" }
}
& (Join-Path $PSScriptRoot 'telepit.ps1') -Frissites
Write-Host "Csere után is fut: $((Varj-Ra 'csere').verzio)"
if (-not (Get-ChildItem (Join-Path $Adat 'mentesek'))) { throw 'A csere előtt nem készült mentés.' }

& (Join-Path $PSScriptRoot 'fejleszt.ps1') -Proba
if (-not (Test-Path (Join-Path $Adat 'fejlesztes\mappa.txt'))) { throw 'Alfréd nem tudja, hol a fejlesztői másolat.' }
$env:ALFRED_ADAT = $null

& (Join-Path $PSScriptRoot 'eltavolit.ps1')
Start-Sleep 2
try { Invoke-RestMethod http://localhost:8790/api/en | Out-Null; $fut = $true } catch { $fut = $false }
if ($fut) { throw 'Eltávolítás után is fut.' }
if (-not (Test-Path (Join-Path $Adat 'alfred.db'))) { throw 'Az adatok nem maradtak meg.' }
Write-Host 'Minden rendben.'
