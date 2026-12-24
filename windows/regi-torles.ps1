# A régi Alfréd (win-1.x … win-10.x, a C:\Alfred mappából futó változat) eltávolítása.
# Az új Alfrédhoz (AlfredMag) nem nyúl. Előtte a régi adatokról zipet készít a Dokumentumok mappába.
# -Proba: csak kiírja, mit találna és mit tenne; semmit nem töröl (a CI ezzel próbálja ki).
# -Igen:  nem kér begépelt megerősítést (a telepítő már megkérdezte).
# -Gyoker, -Roaming, -Local, -Asztal, -Inditopult, -Programok, -Dokumentumok: tesztekhez felülírható útvonalak.
param(
    [switch]$Proba,
    [switch]$Igen,
    [string]$Gyoker = 'C:\Alfred',
    [string]$Roaming = (Join-Path $env:APPDATA 'Alfred'),
    [string]$Local = (Join-Path $env:LOCALAPPDATA 'Alfred'),
    [string]$Asztal = [Environment]::GetFolderPath('Desktop'),
    [string]$Inditopult = [Environment]::GetFolderPath('Startup'),
    [string]$Programok = [Environment]::GetFolderPath('Programs'),
    [string]$Dokumentumok = [Environment]::GetFolderPath('MyDocuments')
)
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }

function Lepes([string]$szoveg) { Write-Host "`n$szoveg" -ForegroundColor Cyan }

# Biztonsági zár: csak pontosan ezek a mappák törölhetők, és egyik sem lehet az új Alfréd mappája.
$mappak = @($Gyoker, $Roaming, $Local) | Where-Object { $_ }
foreach ($m in $mappak) {
    $teljes = [IO.Path]::GetFullPath($m).TrimEnd('\', '/')
    if ($teljes -match 'AlfredMag' -or (Split-Path $teljes -Leaf) -ne 'Alfred' -or $teljes.Length -lt 8) {
        throw "Ezt a mappát nem törlöm, mert nem a régi Alfrédé: $teljes"
    }
}
# A telepítő maga sem lehet a törlendő mappákban (például C:\Alfred alá kicsomagolva).
$innen = [IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\') + '\'
foreach ($m in $mappak) {
    if ($innen.StartsWith([IO.Path]::GetFullPath($m).TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "A telepítő a régi Alfréd mappájában van ($m). Csomagold ki máshová (például a Letöltésekbe), és indítsd onnan."
    }
}
$parancsikonok = @(
    (Join-Path $Inditopult 'Alfred.lnk'),
    (Join-Path $Programok 'Alfred.lnk'),
    (Join-Path $Asztal 'Alfréd.lnk'),
    (Join-Path $Asztal 'Alfréd frissítése.lnk'),
    (Join-Path $Asztal 'Alfréd – telefon.lnk'),
    (Join-Path $Asztal 'Alfred.lnk')
)

Lepes 'A régi Alfréd keresése'
$talalt = @($mappak | Where-Object { Test-Path $_ }) + @($parancsikonok | Where-Object { Test-Path -LiteralPath $_ })
if (-not $talalt) { Write-Host 'Nincs régi Alfréd ezen a gépen.'; exit 0 }
$talalt | ForEach-Object { Write-Host "  $_" }
Write-Host 'Az új Alfréd (AlfredMag) mappáihoz nem nyúlok.'

if ($Proba) { Write-Host "`nPróba: ezeket törölném, előtte mentéssel. Most semmit nem töröltem."; exit 0 }
if (-not $Igen) {
    $v = Read-Host "`nTöröljem a régi Alfrédot? Előtte a régi adatokról mentés készül a Dokumentumokba. Írd be: TOROL"
    if ($v.Trim() -ne 'TOROL') { Write-Host 'Rendben, nem töröltem semmit.'; exit 0 }
}

Lepes '1. A régi Alfréd leállítása'
$tokenF = Join-Path $Roaming 'web.token'
if (Test-Path $tokenF) {
    try {
        $t = (Get-Content $tokenF -Raw).Trim()
        Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8787/api/shell/quit' -Headers @{ Authorization = "Bearer $t" } -TimeoutSec 5 | Out-Null
        Start-Sleep -Seconds 3
        Write-Host '  Szabályosan leállt.'
    } catch { Write-Host '  Nem válaszolt; a folyamatait állítom le.' }
}
$gy = [regex]::Escape([IO.Path]::GetFullPath($Gyoker).TrimEnd('\'))
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object { ($_.ExecutablePath -and $_.ExecutablePath -match "^$gy\\") -or ($_.CommandLine -and ($_.CommandLine -match "$gy\\" -or $_.CommandLine -match 'alfred-tray\.ps1')) } |
    Where-Object { $_.ProcessId -ne $PID } |
    ForEach-Object { Write-Host "  leállítom: $($_.Name) ($($_.ProcessId))"; Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1

Lepes '2. Mentés a régi adatokról'
$zip = Join-Path $Dokumentumok ('Alfred-regi-mentes-' + (Get-Date).ToString('yyyyMMdd-HHmm') + '.zip')
$ideigl = Join-Path ([IO.Path]::GetTempPath()) ('alfred-regi-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $ideigl | Out-Null
try {
    if (Test-Path $Roaming) { Copy-Item $Roaming (Join-Path $ideigl 'Roaming-Alfred') -Recurse -Force }
    # a hordozható régi változat a C:\Alfred alatt tartotta az adatait
    foreach ($al in 'data', 'home', 'Kimenet') {
        $ut = Join-Path $Gyoker $al
        if (Test-Path $ut) { Copy-Item $ut (Join-Path $ideigl ('C-Alfred-' + $al)) -Recurse -Force }
    }
    $adat = Join-Path $Local 'data'
    if (Test-Path $adat) { Copy-Item $adat (Join-Path $ideigl 'Local-Alfred-data') -Recurse -Force }
    if (Get-ChildItem $ideigl -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 1) {
        Compress-Archive -Path (Join-Path $ideigl '*') -DestinationPath $zip -Force
        Write-Host "  Mentés: $zip"
        Write-Host '  Ebben a régi Alfréd kulcsai és jelszavai is benne lehetnek. Ha átnézted, töröld, vagy tedd biztos helyre (ne felhőbe).' -ForegroundColor Yellow
    } else { Write-Host '  Nem volt menthető régi adat.' }
} catch {
    throw "A mentés nem sikerült ($($_.Exception.Message)), ezért nem töröltem semmit."
} finally { Remove-Item $ideigl -Recurse -Force -ErrorAction SilentlyContinue }

Lepes '3. Parancsikonok'
foreach ($p in $parancsikonok) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force; Write-Host "  törölve: $p" } }

Lepes '4. Program és adatok'
$uninst = Join-Path $Gyoker 'unins000.exe'
if (Test-Path $uninst) {
    Write-Host '  A régi telepítő eltávolítója fut…'
    Start-Process $uninst -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait
}
$maradt = @()
foreach ($m in $mappak) {
    if (-not (Test-Path $m)) { continue }
    try { Remove-Item $m -Recurse -Force; Write-Host "  törölve: $m" } catch { $maradt += $m; Write-Warning "Nem sikerült törölni: $m ($($_.Exception.Message))" }
}

Lepes 'Kész'
if ($maradt) { Write-Host 'Néhány mappa megmaradt: indítsd újra a gépet, és futtasd újra a regi-torles.cmd-t.' }
else { Write-Host 'A régi Alfréd eltávolítva.' }
Write-Host 'Ha a régi Alfréd a Windows indulásakor kikapcsolt más programokat, azokat a Feladatkezelő, Indítási alkalmazások résznél kapcsolhatod vissza.'
Write-Host 'A telefonos elérést az új Alfréd telepítője állítja be (tailscale serve, 8790-es port).'
