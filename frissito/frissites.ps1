<#
  Alfréd frissítő (frissito-1.06) – egy kattintásos csomagcsere.

  Mappaszerkezet (C:\Alfred):
    aktualis\   a futó verzió (ebből indul a menu.cmd)
    elozo\      az előző verzió (visszaálláshoz)
    _uj\        átmeneti mappa a frissítés közben
  Az adatok NEM itt vannak (%APPDATA%\Alfred, %LOCALAPPDATA%\Alfred\data), a frissítés nem nyúl hozzájuk.

  Lépések: a legújabb alfred-win-*.zip megkeresése (Letöltések, C:\Alfred) -> SHA-256 (ha van mellette .sha256,
  ellenőrzi) -> kibontás a _uj mappába -> a Python átvétele az aktualis\py-ból (nincs újra letöltés) ->
  teljes tesztcsomag -> ha zöld: aktualis -> elozo, _uj -> aktualis. Ha piros: a régi marad, semmi nem cserélődik.

  Használat:  frissites.cmd            (frissítés)
              frissites.cmd -Vissza    (visszaállás az előző verzióra)
              frissites.cmd -Zip <út>  (adott zip-ből)
  Windows PowerShell 5.1-gyel és PowerShell 7-tel is működik.
#>
param(
    [switch]$Vissza,
    [string]$Zip = ""
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}

$Gyoker = $PSScriptRoot; if (-not $Gyoker) { $Gyoker = (Get-Location).Path }
$Akt = Join-Path $Gyoker "aktualis"
$Elozo = Join-Path $Gyoker "elozo"
$Uj = Join-Path $Gyoker "_uj"
$JelUt = Join-Path $Gyoker "frissites-jelentes.txt"
$sorok = New-Object System.Collections.Generic.List[string]

function L([string]$s, [string]$szin = "Gray") { $sorok.Add($s); Write-Host $s -ForegroundColor $szin }
function Verzio([string]$mappa) {
    $f = Join-Path $mappa "app\alfred\__init__.py"
    if (-not (Test-Path $f)) { return "nincs" }
    $m = Select-String -Path $f -Pattern '__build__\s*=\s*"([^"]+)"' | Select-Object -First 1
    if ($m) { return $m.Matches[0].Groups[1].Value }
    return "ismeretlen"
}
function Vege([int]$kod) {
    L ""
    L ("Jelentés: " + $JelUt)
    $txt = ($sorok -join "`r`n")
    [IO.File]::WriteAllText($JelUt, $txt, (New-Object System.Text.UTF8Encoding($false)))
    try { Set-Clipboard -Value $txt } catch {}
    L "A jelentés a vágólapon is ott van." "Cyan"
    exit $kod
}
function AlfredLeallit {
    # frissito-1.06 (W4.1): a háttérben (tálcáról) futó Alfrédot mentéssel leállítja, hogy a mappa cserélhető legyen.
    $tf = Join-Path $env:APPDATA "Alfred\web.token"
    if (-not (Test-Path $tf)) { return $false }
    $h = @{ Authorization = ("Bearer " + (Get-Content $tf -Raw).Trim()) }
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8787/api/state" -Headers $h -TimeoutSec 3 | Out-Null } catch { return $false }
    L "A háttérben futó Alfrédot mentéssel leállítom a csere idejére..."
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8787/api/shell/quit" -Headers $h -Method Post -Body "{}" -ContentType "application/json" -TimeoutSec 5 | Out-Null } catch {}
    for ($i = 0; $i -lt 40; $i++) {
        Start-Sleep -Milliseconds 500
        try { Invoke-RestMethod -Uri "http://127.0.0.1:8787/api/state" -Headers $h -TimeoutSec 2 | Out-Null } catch { break }
    }
    # frissito-1.06: a webes rész leállása után a mag még ment (adatbázis-mentés): megvárjuk, hogy a FOLYAMAT is kilépjen
    for ($i = 0; $i -lt 120; $i++) {
        if (-not (MappaFolyamatok $Akt)) { L "Az Alfréd leállt (mentés kész)."; return $true }
        Start-Sleep -Milliseconds 500
    }
    L "Az Alfréd 60 mp alatt sem lépett ki teljesen: zárd be a tálcáról (Kilépés), majd futtasd újra." "Yellow"
    return $true
}
function MappaFolyamatok([string]$mappa) {
    # az ebből a mappából futó programok (pl. aktualis\py\pythonw.exe)
    $m = (Resolve-Path -LiteralPath $mappa -ErrorAction SilentlyContinue)
    if (-not $m) { return @() }
    $pre = $m.Path.TrimEnd("\") + "\"
    return @(Get-Process -ErrorAction SilentlyContinue | Where-Object { try { $_.Path -and $_.Path.StartsWith($pre, [StringComparison]::OrdinalIgnoreCase) } catch { $false } })
}
function AlfredUjraindit([bool]$futott) {
    $v = Join-Path $Akt "inditas-alfred.vbs"
    if ($futott -and (Test-Path $v)) {
        Start-Process -FilePath (Join-Path $env:WINDIR "System32\wscript.exe") -ArgumentList @(('"' + $v + '"'), "-NoWindow")
        L "Az Alfréd újraindul a háttérben (tálca)."
    }
}
function Csere([string]$honnan, [string]$hova) {
    # mappa-átnevezés; frissito-1.06: 20 mp-ig újrapróbálja (a Windows a kilépés után kicsit később engedi el a fájlokat)
    for ($i = 0; $i -lt 10; $i++) {
        try { Rename-Item -LiteralPath $honnan -NewName (Split-Path $hova -Leaf) -ErrorAction Stop; return }
        catch { Start-Sleep -Seconds 2 }
    }
    $fut = @(MappaFolyamatok $honnan | ForEach-Object { $_.ProcessName + " (" + $_.Id + ")" })
    $miert = ""
    if ($fut.Count) { $miert = " Ebből a mappából fut: " + ($fut -join ", ") + "." }
    throw ("Nem tudom átnevezni: " + $honnan + "." + $miert + " Zárd be a nyitott menu.cmd (parancssor) ablakokat és a tálcán az Alfrédot (Kilépés), majd futtasd újra.")
}

L ("Alfréd frissítő (frissito-1.06) – " + (Get-Date -Format "yyyy-MM-dd HH:mm"))
L ("Mappa: " + $Gyoker)
L ("Jelenlegi verzió: " + (Verzio $Akt))

try {
    # ------------------------------------------------------------ visszaállás
    if ($Vissza) {
        if (-not (Test-Path $Elozo)) { L "Nincs előző verzió (elozo mappa), nincs mire visszaállni." "Yellow"; Vege 1 }
        $tmp = Join-Path $Gyoker "_csere"
        if (Test-Path $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
        $futott = AlfredLeallit
        if (Test-Path $Akt) { Csere $Akt $tmp }
        Csere $Elozo $Akt
        if (Test-Path $tmp) { Csere $tmp $Elozo }
        L ("Visszaállva. Most futó verzió: " + (Verzio $Akt)) "Green"
        AlfredUjraindit $futott
        Vege 0
    }

    # ------------------------------------------------------------ 1. a csomag megkeresése
    if ($Zip) {
        $csomag = Get-Item -LiteralPath $Zip
    } else {
        $helyek = @((Join-Path $env:USERPROFILE "Downloads"), $Gyoker) | Where-Object { Test-Path $_ }
        # frissito-1.01: a legmagasabb VERZIÓSZÁMÚ csomag (nem a legújabb dátumú); azonos verziónál a frissebb fájl
        $csomag = Get-ChildItem -Path $helyek -Filter "alfred-win-*.zip" -File -ErrorAction SilentlyContinue |
            ForEach-Object {
                $v = $null
                if ($_.Name -match '^alfred-win-(\d+)\.(\d+)') { $v = [version]("{0}.{1}" -f $matches[1], $matches[2]) }
                [pscustomobject]@{ F = $_; V = $v; T = $_.LastWriteTime }
            } | Where-Object { $_.V } | Sort-Object V, T -Descending | Select-Object -First 1 | ForEach-Object { $_.F }
    }
    if (-not $csomag) { L "Nem találok alfred-win-*.zip fájlt a Letöltések vagy a C:\Alfred mappában. Töltsd le a csomagot a chatből." "Yellow"; Vege 1 }
    L ("Csomag: " + $csomag.FullName + " (" + [math]::Round($csomag.Length / 1KB) + " KB, " + $csomag.LastWriteTime.ToString("yyyy-MM-dd HH:mm") + ")")

    # ------------------------------------------------------------ 2. ellenőrzőösszeg
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $csomag.FullName).Hash.ToLower()
    L ("SHA-256: " + $hash)
    $hf = $csomag.FullName + ".sha256"
    if (Test-Path $hf) {
        $vart = ((Get-Content -LiteralPath $hf -Raw).Trim() -split '\s+')[0].ToLower()
        if ($vart -ne $hash) { L ("HIBA: a hash nem egyezik a " + (Split-Path $hf -Leaf) + " fájlban lévővel. Nem telepítem.") "Red"; Vege 1 }
        L "A hash egyezik a .sha256 fájllal." "Green"
    } else {
        L "(Nincs mellette .sha256 fájl: a hash-t a chatben kapott értékkel vetheted össze.)"
    }

    # ------------------------------------------------------------ 3. kibontás
    if (Test-Path $Uj) { Remove-Item -LiteralPath $Uj -Recurse -Force }
    $kibont = Join-Path $Gyoker "_kibont"
    if (Test-Path $kibont) { Remove-Item -LiteralPath $kibont -Recurse -Force }
    Expand-Archive -LiteralPath $csomag.FullName -DestinationPath $kibont -Force
    $belso = Get-ChildItem -LiteralPath $kibont -Directory | Where-Object { Test-Path (Join-Path $_.FullName "app\alfred\__init__.py") } | Select-Object -First 1
    if (-not $belso) {
        if (Test-Path (Join-Path $kibont "app\alfred\__init__.py")) { $belso = Get-Item -LiteralPath $kibont }
        else { L "HIBA: a zip-ben nincs app\alfred mappa – ez nem Alfréd-csomag." "Red"; Remove-Item -LiteralPath $kibont -Recurse -Force; Vege 1 }
    }
    Move-Item -LiteralPath $belso.FullName -Destination $Uj
    if (Test-Path $kibont) { Remove-Item -LiteralPath $kibont -Recurse -Force }
    $ujVerzio = Verzio $Uj
    L ("Új verzió: " + $ujVerzio)

    # ------------------------------------------------------------ 4. Python átvétele (nincs újratöltés)
    $regiPy = Join-Path $Akt "py\python.exe"
    if ((Test-Path $regiPy) -and -not (Test-Path (Join-Path $Uj "py\python.exe"))) {
        Copy-Item -LiteralPath (Join-Path $Akt "py") -Destination (Join-Path $Uj "py") -Recurse
        L "A beágyazott Pythont átvettem az előző verzióból."
    }
    if (-not (Test-Path (Join-Path $Uj "py\python.exe"))) {
        L "A Python még nincs meg: a csomag saját telepítője letölti (első alkalom, kb. 11 MB)..."
        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Uj "alfred-win.ps1") -Mod Tesztek | Out-Null
        if (-not (Test-Path (Join-Path $Uj "py\python.exe"))) { L "HIBA: a Python letöltése nem sikerült. A régi verzió marad." "Red"; Vege 1 }
    }

    # ------------------------------------------------------------ 5. tesztek
    L "Tesztek futnak (kb. 1 perc)..."
    $py = Join-Path $Uj "py\python.exe"
    $appDir = Join-Path $Uj "app"
    $teszthome = Join-Path $env:TEMP ("alfred-teszt-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
    New-Item -ItemType Directory -Path $teszthome | Out-Null
    $env:HOME = $teszthome
    $env:PYTHONUTF8 = "1"; $env:PYTHONIOENCODING = "utf-8"      # frissito-1.02: ugyanúgy, mint a menü (alfred-win.ps1)
    $kimenet = Join-Path $teszthome "tesztek.txt"
    $p = Start-Process -FilePath $py -ArgumentList @("-W", "ignore", "-m", "unittest", "discover", "-s", "tests", "-t", ".") `
        -WorkingDirectory $appDir -NoNewWindow -Wait -PassThru -RedirectStandardError $kimenet -RedirectStandardOutput (Join-Path $teszthome "out.txt")
    $tesztSzoveg = (Get-Content -LiteralPath $kimenet -Raw -Encoding UTF8 -ErrorAction SilentlyContinue)      # frissito-1.03: UTF-8 (PS 5.1 alapból ANSI)
    if (-not $tesztSzoveg) { $tesztSzoveg = "" }
    $osszeg = ($tesztSzoveg -split "`r?`n" | Where-Object { $_ -match '^(Ran \d+ tests|OK|FAILED)' }) -join " | "
    L ("Eredmény: " + $osszeg + " | kilépési kód: " + $p.ExitCode)
    $hibak = @($tesztSzoveg -split "`r?`n" | Where-Object { $_ -match '^(FAIL|ERROR): ' })
    if ($hibak.Count -gt 0) {
        L ("Hibás tesztek (" + $hibak.Count + " db, legfeljebb 30), mindegyiknél az utolsó hibasor:")
        # frissito-1.02: a hibablokkok (====== között) fejléce + az utolsó nem üres sora (a kivétel szövege)
        $blokkok = [regex]::Split($tesztSzoveg, '(?m)^={20,}\s*$')
        $db = 0
        foreach ($b in $blokkok) {
            $bs = @($b -split "`r?`n" | Where-Object { $_.Trim() -and $_ -notmatch '^-{20,}' })
            $fej = $bs | Where-Object { $_ -match '^(FAIL|ERROR): ' } | Select-Object -First 1
            if (-not $fej) { continue }
            $vege = @($bs | Where-Object { $_ -notmatch '^(Ran \d+ tests|OK|FAILED)' })
            $utolso = $vege[-1]
            L ("  " + $fej)
            L ("      -> " + $utolso.Trim().Substring(0, [math]::Min(220, $utolso.Trim().Length)))
            $db++
            if ($db -ge 30) { break }
        }
    }
    try { Remove-Item -LiteralPath $teszthome -Recurse -Force } catch {}

    if ($p.ExitCode -ne 0) {
        L ("A tesztek NEM zöldek: a régi verzió marad (" + (Verzio $Akt) + "). Az új a " + $Uj + " mappában van, ha meg akarod nézni.") "Yellow"
        Vege 1
    }

    # ------------------------------------------------------------ 6. csere
    $futott = AlfredLeallit
    if (Test-Path $Elozo) { Remove-Item -LiteralPath $Elozo -Recurse -Force }
    if (Test-Path $Akt) { Csere $Akt $Elozo }
    Csere $Uj $Akt
    AlfredUjraindit $futott
    try {
        # frissito-1.06: ha az új csomag újabb frissítőt hoz, azt teszi a helyére (a mostani futást nem zavarja)
        $ujf = Join-Path $Akt "frissito\frissites.ps1"
        if (Test-Path $ujf) {
            $v = { param($f) $m = Select-String -Path $f -Pattern 'frissito-(\d+)\.(\d+)' | Select-Object -First 1; if ($m) { [int]$m.Matches[0].Groups[1].Value * 100 + [int]$m.Matches[0].Groups[2].Value } else { 0 } }
            if ((& $v $ujf) -gt (& $v $PSCommandPath)) {
                Copy-Item $ujf (Join-Path $Gyoker "frissites.ps1") -Force
                Copy-Item (Join-Path $Akt "frissito\frissites.cmd") (Join-Path $Gyoker "frissites.cmd") -Force
                L "A frissítő is frissült (a csomagból)."
            }
        }
    } catch {}
    L ("KÉSZ: a futó verzió most " + (Verzio $Akt) + ". Az előző (" + (Verzio $Elozo) + ") az elozo mappában van; visszaállás: frissites.cmd -Vissza") "Green"
    L ("Indítás: " + (Join-Path $Akt "menu.cmd"))
    Vege 0
} catch {
    L ("HIBA: " + $_.Exception.Message) "Red"
    Vege 1
}
