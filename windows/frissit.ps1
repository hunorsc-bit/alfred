# Alfréd cseréje az alkalmazáson belüli frissítéshez. Alfréd indítja külön, ablak nélküli folyamatként.
# Lépések: leállítás, mentés, az új program egy _uj mappába, ellenőrzés, majd átnevezés: a régi az `elozo` mappába, az új a helyére.
# Ha az új változat másfél percen belül nem válaszol a saját verziójával, visszaállítja a régit.
# Az eredményt az adatmappa frissites\eredmeny.json fájljába írja; Alfréd induláskor megírja a beszélgetésbe.
# -Proba: a CI-ban fut, leállítás, mentés és indítás nélkül; -ProbaNemValaszol: úgy tesz, mintha az új nem indulna el.
# Figyelem: Windows PowerShell 5.1-ben a magyar idézőjel karakter is idézőjelnek számít, ezért szövegben nem használjuk.
param(
    [Parameter(Mandatory)] [string]$Cel,
    [Parameter(Mandatory)] [string]$Python,
    [Parameter(Mandatory)] [string]$Adat,
    [int]$Port = 8790,
    [string]$Regi = '',
    [string]$Uj = '',
    [string]$Verzio = '',
    [switch]$Vissza,
    [switch]$Proba,
    [switch]$ProbaNemValaszol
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
function Alfred([string[]]$argumentumok) {
    # ablak nélkül fut, a kilépési kódot adja vissza
    $p = Start-Process (Pythonw) -ArgumentList (@('-m', 'alfred') + $argumentumok) -WorkingDirectory $Cel -WindowStyle Hidden -Wait -PassThru
    return $p.ExitCode
}
function Indit {
    if ($Proba) { return }
    Start-Process (Pythonw) -ArgumentList '-m', 'alfred', '--felugyelt' -WorkingDirectory $Cel -WindowStyle Hidden
}
function Valaszol([string]$vart) {
    if ($Proba) { return (-not $ProbaNemValaszol) }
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
    Alfred @('--leallit') | Out-Null
    Start-Sleep -Seconds 2
    # Ha a szabályos leállás nem sikerült: csak azt a két folyamatot, amelynek az azonosítóját Alfréd felírta.
    foreach ($nev in 'alfred.pid', 'felugyelo.pid') {
        $f = Join-Path $Adat $nev
        if (-not (Test-Path $f)) { continue }
        $az = 0
        if ([int]::TryParse((Get-Content $f -Raw).Trim(), [ref]$az)) {
            $p = Get-Process -Id $az -ErrorAction SilentlyContinue
            if ($p -and $p.ProcessName -match '^pythonw?$') { L "leállítom: $az"; Stop-Process -Id $az -Force -ErrorAction SilentlyContinue }
        }
        Remove-Item $f -Force -ErrorAction SilentlyContinue
    }
}
function Athelyez([string]$honnan, [string]$hova) {
    # a víruskereső vagy egy épp kilépő folyamat pár másodpercig foghatja a fájlokat
    for ($i = 1; $i -le 5; $i++) {
        try { Move-Item $honnan $hova -ErrorAction Stop; return } catch { if ($i -eq 5) { throw }; Start-Sleep -Seconds 2 }
    }
}

$program = Join-Path $Cel 'alfred'
$elozo = Join-Path $Cel 'elozo'
$elozoProgram = Join-Path $elozo 'alfred'
$csere = Join-Path $Cel '_csere'
$ujHely = Join-Path $Cel '_uj'
$leallitva = $false
$mentes = $null
L ('indul: ' + $(if ($Vissza) { 'visszaállás' } else { "frissítés $Regi -> $Verzio" }))
if (-not $Proba) { Start-Sleep -Seconds 3 }   # Alfréd előbb még válaszol a telefonnak

# Visszaállítja a beállított régi változatot, bármilyen félkész állapotból.
function Helyreallit([string]$celVerzio) {
    if ((Verzio-Itt $Cel) -eq $celVerzio) { return }
    if ((Verzio-Itt $elozo) -eq $celVerzio) {
        if (Test-Path $program) {
            if (Test-Path $csere) { Remove-Item $csere -Recurse -Force }
            Athelyez $program $csere
        }
        Athelyez $elozoProgram $program
        if (Test-Path $csere) { Athelyez $csere $elozoProgram }
    }
}

try {
    $indulo = Verzio-Itt $Cel
    if ($Vissza) {
        $Verzio = Verzio-Itt $elozo
        if (-not $Verzio) { throw 'Nincs előző változat.' }
    } else {
        if (-not $Uj -or -not (Test-Path (Join-Path $Uj 'alfred\__init__.py'))) { throw 'Az új változat mappája hiányzik.' }
        if ((Verzio-Itt $Uj) -ne $Verzio) { throw 'Az új mappában más verzió van, mint amit telepítenem kellene.' }
        # előbb a program mellé másoljuk és ellenőrizzük; a csere utána egyetlen átnevezés
        foreach ($m in $ujHely, $csere) { if (Test-Path $m) { Remove-Item $m -Recurse -Force } }
        New-Item -ItemType Directory -Force $ujHely | Out-Null
        Copy-Item (Join-Path $Uj 'alfred') $ujHely -Recurse -Force
        Get-ChildItem (Join-Path $ujHely 'alfred') -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force
        if ((Verzio-Itt $ujHely) -ne $Verzio) { throw 'Az új program másolata hiányos.' }
    }

    Leallit
    $leallitva = $true
    if (-not $Proba) {
        if ((Alfred @('--mentes')) -ne 0) { throw 'A mentés nem sikerült, ezért nem cseréltem.' }
        $mentes = Get-ChildItem (Join-Path $Adat 'mentesek') -Filter '*.zip' | Sort-Object LastWriteTime | Select-Object -Last 1
    }

    New-Item -ItemType Directory -Force $elozo | Out-Null
    if ($Vissza) {
        # csere: a mostani az `elozo`-be kerül, így a visszaállás is visszacsinálható
        Athelyez $program $csere
        Athelyez $elozoProgram $program
        Athelyez $csere $elozoProgram
    } else {
        if (Test-Path $elozoProgram) { Remove-Item $elozoProgram -Recurse -Force }
        Athelyez $program $elozoProgram
        Athelyez (Join-Path $ujHely 'alfred') $program
        Remove-Item $ujHely -Recurse -Force -ErrorAction SilentlyContinue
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
        else { Eredmeny $true "Frissítettem: $Regi -> $Verzio. A régi változat megmaradt; ha baj van vele, mondd: állj vissza az előző változatra." $Verzio }
        exit 0
    }

    # az új nem válaszolt: vissza a régire
    L 'az új változat nem válaszolt, visszaállítom a régit'
    Leallit
    Helyreallit $indulo
    # Az új változat átalakíthatta az adattárat, amit a régi már nem tud olvasni: a csere előtti mentés kerül vissza.
    if ($mentes -and (Alfred @('--visszatolt', ('"' + $mentes.FullName + '"'))) -ne 0) { L 'a csere előtti mentést nem sikerült visszatölteni' }
    Indit
    $regiV = Verzio-Itt $Cel
    if (Valaszol $regiV) { Eredmeny $false "A(z) $Verzio változat nem indult el, ezért visszaállítottam a régit ($regiV). A részletek: $naplo" $regiV }
    else { Eredmeny $false "A frissítés nem sikerült, és a régi változat sem válaszol. Indítsd el a Start menüből az Alfrédot. Napló: $naplo" $regiV }
    exit 1
} catch {
    $hiba = $_.Exception.Message
    try { if ($indulo) { Helyreallit $indulo } } catch { L ('a helyreállítás sem sikerült: ' + $_.Exception.Message) }
    Eredmeny $false ('A frissítés nem sikerült: ' + $hiba) (Verzio-Itt $Cel)
    if ($leallitva) { Indit }
    exit 1
}
