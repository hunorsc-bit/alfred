# Windowsos próba a CI-ban: a régi Alfréd törlése és a frissítő cseréje, kamu mappákon.
$ErrorActionPreference = 'Stop'
$gy = Join-Path ([IO.Path]::GetTempPath()) ('alfred-proba-' + [guid]::NewGuid().ToString('N'))
function Kell([bool]$feltetel, [string]$mi) {
    if (-not $feltetel) {
        foreach ($f in (Join-Path $gy 'Adat\frissites\eredmeny.json'), (Join-Path $gy 'Adat\frissites\frissit.log')) { if (Test-Path $f) { Write-Host "--- $f"; Get-Content $f -Encoding UTF8 | Write-Host } }
        throw "HIBA: $mi"
    }
    Write-Host "rendben: $mi"
}
function Init([string]$mappa, [string]$v) {
    New-Item -ItemType Directory -Force (Join-Path $mappa 'alfred') | Out-Null
    Set-Content (Join-Path $mappa 'alfred\__init__.py') "__version__ = `"$v`"" -Encoding UTF8
}

# --- régi Alfréd törlése
$regi = Join-Path $gy 'C\Alfred'; $roaming = Join-Path $gy 'Roaming\Alfred'; $local = Join-Path $gy 'Local\Alfred'
$uj = Join-Path $gy 'Local\AlfredMag'; $asztal = Join-Path $gy 'Asztal'; $dok = Join-Path $gy 'Dok'
foreach ($m in $regi, (Join-Path $roaming 'x'), (Join-Path $local 'data'), (Join-Path $local 'edge-profil'), $uj, $asztal, $dok) { New-Item -ItemType Directory -Force $m | Out-Null }
Set-Content (Join-Path $local 'data\alfred.db') 'regi adat'
New-Item -ItemType Directory -Force (Join-Path $regi 'home') | Out-Null
Set-Content (Join-Path $regi 'home\data.key') 'kulcs'
Set-Content (Join-Path $uj 'alfred.db') 'uj adat'
Set-Content (Join-Path $asztal 'Alfréd.lnk') 'x'
$ut = @{ Gyoker = $regi; Roaming = $roaming; Local = $local; Asztal = $asztal; Inditopult = $asztal; Programok = $asztal; Dokumentumok = $dok }
& (Join-Path $PSScriptRoot '..\windows\regi-torles.ps1') -Proba @ut
Kell (Test-Path $regi) 'próbamódban nem töröl'
& (Join-Path $PSScriptRoot '..\windows\regi-torles.ps1') -Igen @ut
Kell (-not (Test-Path $regi) -and -not (Test-Path $roaming) -and -not (Test-Path $local)) 'a régi mappák törölve'
Kell (-not (Test-Path (Join-Path $asztal 'Alfréd.lnk'))) 'a régi parancsikon törölve'
Kell (Test-Path (Join-Path $uj 'alfred.db')) 'az AlfredMag érintetlen'
$zip = Get-ChildItem $dok -Filter 'Alfred-regi-mentes-*.zip'
Kell ($zip.Count -eq 1) 'mentés készült'
$ki = Join-Path $gy 'kibont'; Expand-Archive $zip.FullName $ki
Kell (Test-Path (Join-Path $ki 'Local-Alfred-data\alfred.db')) 'a mentésben benne az adat'
Kell (-not (Test-Path (Join-Path $ki 'edge-profil'))) 'a böngészőprofil nem kerül a mentésbe'
Kell (Test-Path (Join-Path $ki 'C-Alfred-home\data.key')) 'a hordozható változat adatai is a mentésben'
$hiba = $false; try { & (Join-Path $PSScriptRoot '..\windows\regi-torles.ps1') -Igen -Gyoker $uj -Roaming $uj -Local $uj } catch { $hiba = $true }
Kell ($hiba -and (Test-Path $uj)) 'az AlfredMag mappát nem hajlandó törölni'

# --- frissítő csere és visszaállás
$cel = Join-Path $gy 'Program'; $csomag = Join-Path $gy 'uj-0.9.0'; $adat = Join-Path $gy 'Adat'
Init $cel '0.4.0'; Init $csomag '0.9.0'
New-Item -ItemType Directory -Force (Join-Path $csomag 'windows') | Out-Null
Copy-Item (Join-Path $PSScriptRoot '..\windows\*.ps1') (Join-Path $csomag 'windows')
$f = Join-Path $PSScriptRoot '..\windows\frissit.ps1'
& $f -Proba -Cel $cel -Python 'python' -Adat $adat -Regi '0.4.0' -Uj $csomag -Verzio '0.9.0'
Kell ((Get-Content (Join-Path $cel 'alfred\__init__.py') -Raw) -match '0\.9\.0') 'az új változat a helyén'
Kell ((Get-Content (Join-Path $cel 'elozo\alfred\__init__.py') -Raw) -match '0\.4\.0') 'a régi az elozo mappában'
Kell (Test-Path (Join-Path $cel 'windows\frissit.ps1')) 'a frissítő szkript a program mellett'
$e = Get-Content (Join-Path $adat 'frissites\eredmeny.json') -Raw -Encoding UTF8 | ConvertFrom-Json
Kell ($e.jo -and $e.verzio -eq '0.9.0' -and $e.szoveg -match 'állj vissza') 'eredmény: sikerült, a teljes szöveggel'
& $f -Proba -Vissza -Cel $cel -Python 'python' -Adat $adat -Regi '0.9.0'
Kell ((Get-Content (Join-Path $cel 'alfred\__init__.py') -Raw) -match '0\.4\.0') 'visszaállás: a régi a helyén'
Kell ((Get-Content (Join-Path $cel 'elozo\alfred\__init__.py') -Raw) -match '0\.9\.0') 'visszaállás után az új az elozo mappában'
Init (Join-Path $gy 'rossz') '0.8.0'
& $f -Proba -Cel $cel -Python 'python' -Adat $adat -Regi '0.4.0' -Uj (Join-Path $gy 'rossz') -Verzio '0.9.0'
$e = Get-Content (Join-Path $adat 'frissites\eredmeny.json') -Raw -Encoding UTF8 | ConvertFrom-Json
Kell (-not $e.jo -and ((Get-Content (Join-Path $cel 'alfred\__init__.py') -Raw) -match '0\.4\.0')) 'eltérő verziójú csomagot nem telepít'
& $f -Proba -ProbaNemValaszol -Cel $cel -Python 'python' -Adat $adat -Regi '0.4.0' -Uj $csomag -Verzio '0.9.0'
$e = Get-Content (Join-Path $adat 'frissites\eredmeny.json') -Raw -Encoding UTF8 | ConvertFrom-Json
Kell (-not $e.jo -and ((Get-Content (Join-Path $cel 'alfred\__init__.py') -Raw) -match '0\.4\.0')) 'ha az új nem válaszol, a régi visszakerül'
Kell ((Get-Content (Join-Path $cel 'elozo\alfred\__init__.py') -Raw) -match '0\.9\.0') 'a hibás új az elozo mappában marad'
Kell (-not (Test-Path (Join-Path $cel '_uj')) -and -not (Test-Path (Join-Path $cel '_csere'))) 'nem marad félkész mappa'
# --- telepítő: a nem futó Ollama nem állíthatja meg (a 0.5.0 itt leállt)
. (Join-Path $PSScriptRoot '..\windows\kozos.ps1')
$m = Ollama-Modellek 'http://127.0.0.1:9'
Kell ($null -eq $m) 'nem futó Ollamánál nincs modellista, és nincs hiba'
$m = Ollama-Indit -Var 2 -Cim 'http://127.0.0.1:9'
Kell ($null -eq $m) 'az indítás kísérlete sem állítja meg a telepítőt'
# --- fejlesztői másolat: a régi ágról a fő ágra áll, félbehagyott munkához nem nyúl
$forras = Join-Path $gy 'forras'; $masolat = Join-Path $gy 'masolat'
function Ment([string]$szoveg) { Set-Content 'a.txt' $szoveg; & git add a.txt; & git -c user.name=proba -c user.email=proba@example.com commit --quiet -m $szoveg }
New-Item -ItemType Directory -Force $forras | Out-Null
Push-Location $forras; & git init --quiet; & git checkout --quiet -b main; Ment 'elso'; & git branch uj-alfred; Pop-Location
& git clone --quiet --branch uj-alfred $forras $masolat
Push-Location $forras; Ment 'masodik'; Pop-Location
Push-Location $masolat
Set-Content 'a.txt' 'felbehagyott'; Fejleszto-Frissit
Kell ((Get-Content 'a.txt') -eq 'felbehagyott' -and (& git rev-parse --abbrev-ref HEAD) -eq 'uj-alfred') 'félbehagyott fejlesztéshez nem nyúl'
& git checkout --quiet -- a.txt; Fejleszto-Frissit
Kell ((Get-Content 'a.txt') -eq 'masodik' -and (& git rev-parse --abbrev-ref HEAD) -eq 'main') 'a régi másolat a fő ág legújabb állapotára áll'
Push-Location $forras; Ment 'harmadik'; Pop-Location
Fejleszto-Frissit
Kell ((Get-Content 'a.txt') -eq 'harmadik') 'a következő indításkor is frissül'
Pop-Location
Remove-Item $gy -Recurse -Force -ErrorAction SilentlyContinue
Write-Host 'Windowsos próba kész.'
$global:LASTEXITCODE = 0
exit 0

