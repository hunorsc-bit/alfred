# Alfréd cseréje az alkalmazáson belüli frissítéshez. Alfréd indítja külön, ablak nélküli folyamatként.
# Lépések: leállítás, mentés, a régi program az `elozo` mappába, az új a helyére, indítás, ellenőrzés.
# Ha az új változat egy percen belül nem válaszol a saját verziójával, visszaállítja a régit.
# Az eredményt az adatmappa frissites\eredmeny.json fájljába írja; Alfréd induláskor megírja a beszélgetésbe.
# -Proba: a CI-ban fut, indítás és ellenőrzés nélkül, csak a cserét és a visszaállást próbálja ki.
param(
    [Parameter(Mandatory)] [string]$Cel,
    [Parameter(Mandatory)] [string]$Python,
    [Parameter(Mandatory)] [string]$Adat,
    [int]$Port = 8790,
    [string]$Regi = '',
    [string]$Uj = '',
    [string]$Verzio = '',
    [switch]$Vissza,
    [switch]$Proba
)
$ErrorActionPreference = 'Stop'
$mappa = Join-Path $Adat 'frissites'
New-Item -ItemType Directory -Force $mappa | Out-Null
$naplo = Join-Path $mappa 'frissit.log'
$env:ALFRED_ADAT = $Adat

function L([string]$s) { Add-Content -Path $naplo -Value ((Get-Date).ToString('yyyy-MM-dd HH:mm:ss') + ' ' + $s) -Encoding UTF8 }
function Eredmeny([bool]$jo, [string]$szoveg, [string]$v) {
    L $szoveg
    $e = [ordered]@{ jo = $jo; szoveg = $szoveg; verzio = $v; ido = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds() }
    [IO.File]::WriteAllText((Join-Path $mappa 'eredmeny.json'), (ConvertTo-Json $e), (New-Object Text.UTF8Encoding($false)))
}
function Verzio-Itt([string]$mappaUt) {
    $f = Join-Path $mappaUt 'alfred\__init__.py'
    if (-not (Test-Path $f)) { return $null }
    $m = [regex]::Match((Get-Content $f -Raw -Encoding UTF8), '__version__\s*=\s*"([^"]+)"')
    if ($m.Success) { return $m.Groups[1].Value } else { return $null }
}
function Pythonw { $w = Join-Path (Split-Path $Python) 'pythonw.exe'; if (Test-Path $w) { $w } else { $Python } }
function Indit {
    if ($Proba) { return }
    Start-Process (Pythonw) -ArgumentList '-m', 'alfred', '--felugyelt' -WorkingDirectory $Cel -WindowStyle Hidden
}
function Valaszol([string]$vart) {
    if ($Proba) { return $true }
    $hatar = (Get-Date).AddSeconds(90)
    while ((Get-Date) -lt $hatar) {
        Start-Sleep -Seconds 3
        try {
            $v = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/en" -TimeoutSec 5
            if ($v.verzio -eq $vart) { return $true }
        } catch { }
    }
    return $false
}
function Leallit {
    if ($Proba) { return }
    Push-Location $Cel
    try { & $Python -m alfred --leallit | Out-Null } catch { } finally { Pop-Location }
    # A felügyelő a szabályos leállás után magától kilép; ami mégis fut ebből a mappából, azt leállítjuk.
    Start-Sleep -Seconds 2
    $mi = [regex]::Escape((Split-Path $Python))
    Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match '-m\s+alfred\b' -and $_.CommandLine -notmatch '--leallit|--mentes' -and $_.ExecutablePath -match "^$mi" } |
        ForEach-Object { L "leállítom: $($_.ProcessId)"; Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

$program = Join-Path $Cel 'alfred'
$elozo = Join-Path $Cel 'elozo'
$csere = Join-Path $Cel '_csere'
$leallitva = $false
L ("indul: " + $(if ($Vissza) { 'visszaállás' } else { "frissítés $Regi -> $Verzio" }))
if (-not $Proba) { Start-Sleep -Seconds 3 }   # Alfréd előbb még válaszol a telefonnak

try {
    if ($Vissza) {
        $Verzio = Verzio-Itt $elozo
        if (-not $Verzio) { throw 'Nincs előző változat.' }
    } else {
        if (-not $Uj -or -not (Test-Path (Join-Path $Uj 'alfred\__init__.py'))) { throw 'Az új változat mappája hiányzik.' }
        if ((Verzio-Itt $Uj) -ne $Verzio) { throw 'Az új mappában más verzió van, mint amit telepítenem kellene.' }
    }

    Leallit
    $leallitva = $true
    if (-not $Proba) {
        Push-Location $Cel
        try { & $Python -m alfred --mentes | Out-Null } finally { Pop-Location }
        if ($LASTEXITCODE -ne 0) { throw 'A mentés nem sikerült, ezért nem cseréltem.' }
    }

    if (Test-Path $csere) { Remove-Item $csere -Recurse -Force }
    New-Item -ItemType Directory -Force $elozo | Out-Null
    if ($Vissza) {
        # csere: a mostani az `elozo`-be kerül, így a visszaállás is visszacsinálható
        Move-Item $program $csere
        Move-Item (Join-Path $elozo 'alfred') $program
        Move-Item $csere (Join-Path $elozo 'alfred')
    } else {
        if (Test-Path (Join-Path $elozo 'alfred')) { Remove-Item (Join-Path $elozo 'alfred') -Recurse -Force }
        Move-Item $program (Join-Path $elozo 'alfred')
        Copy-Item (Join-Path $Uj 'alfred') $Cel -Recurse -Force
        Get-ChildItem $program -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force
        New-Item -ItemType Directory -Force (Join-Path $Cel 'windows') | Out-Null
        foreach ($f in 'frissit.ps1', 'eltavolit.ps1', 'regi-torles.ps1') {
            $ut = Join-Path $Uj "windows\$f"
            if (Test-Path $ut) { Copy-Item $ut (Join-Path $Cel 'windows') -Force }
        }
        if (Test-Path (Join-Path $Uj 'windows\eltavolit.ps1')) { Copy-Item (Join-Path $Uj 'windows\eltavolit.ps1') $Cel -Force }
    }
    L "a program cserélve: $Verzio"

    Indit
    if (Valaszol $Verzio) {
        if ($Vissza) { Eredmeny $true "Visszaálltam az előző változatra: $Verzio." $Verzio }
        else { Eredmeny $true "Frissítettem: $Regi → $Verzio. A régi változat megmaradt, szükség esetén mondd: „állj vissza az előző változatra”." $Verzio }
        exit 0
    }

    # az új nem válaszolt: vissza a régire
    L 'az új változat nem válaszolt, visszaállítom a régit'
    Leallit
    Move-Item $program $csere
    Move-Item (Join-Path $elozo 'alfred') $program
    Move-Item $csere (Join-Path $elozo 'alfred')
    Indit
    $regiV = Verzio-Itt $Cel
    if (Valaszol $regiV) { Eredmeny $false "A(z) $Verzio változat nem indult el, ezért visszaállítottam a régit ($regiV). A részletek: $naplo" $regiV }
    else { Eredmeny $false "A frissítés nem sikerült, és a régi változat sem válaszol. Indítsd el a Start menüből az Alfrédot. Napló: $naplo" $regiV }
    exit 1
} catch {
    Eredmeny $false ("A frissítés nem sikerült: " + $_.Exception.Message) $Regi
    # ha a program mappája hiányzik, a régit tesszük vissza
    if (-not (Test-Path $program) -and (Test-Path (Join-Path $elozo 'alfred'))) { Move-Item (Join-Path $elozo 'alfred') $program }
    if (-not (Test-Path $program) -and (Test-Path $csere)) { Move-Item $csere $program }
    if ($leallitva) { Indit }
    exit 1
}
