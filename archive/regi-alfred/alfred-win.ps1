# Alfréd 10.00 (win-10.00): beágyazott Python + a 3.0-s mag + Tailscale-elérés a telefonról + hang
# Módok: Telepites | Tesztek | TeljesTeszt | TelefonKapcsolat | Onellenorzes | Ellenorzes | Helyi | TelefonServe | Telefon | OllamaIGPU | TailscaleAllapot | Hang
param([ValidateSet('Telepites', 'Tesztek', 'Ellenorzes', 'Helyi', 'TelefonServe', 'Telefon', 'OllamaIGPU', 'TailscaleAllapot', 'Hang', 'FrissitoFrissites', 'Diagnosztika', 'Biztonsagos', 'Eltavolitas', 'Kiwix', 'Telepito', 'Leallitas', 'Kodmodell', 'Beagyazo', 'Kepmodell', 'Indulas', 'IndulasVissza', 'Visszaallitas', 'Onellenorzes', 'TeljesTeszt', 'TelefonKapcsolat', 'Hordozhato', 'EgyUt')][string]$Mod = 'Tesztek', [string]$Modell = 'qwen3:4b')
$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$env:PYTHONUTF8 = '1'; $env:PYTHONIOENCODING = 'utf-8'
$dir = $PSScriptRoot; if (-not $dir) { $dir = (Get-Location).Path }
$app = Join-Path $dir 'app'
$pyDir = Join-Path $dir 'py'
try { Start-Transcript -Path (Join-Path $dir ('alfred-win-log-' + $Mod + '.txt')) -Force | Out-Null } catch { }
$script:out = New-Object System.Collections.Generic.List[string]
function L([string]$s) { [void]$script:out.Add($s); Write-Host $s }
function Sec([string]$t) { L ''; L ('== ' + $t + ' ==') }
function Safe([string]$name, [scriptblock]$b) { try { & $b } catch { L ('  HIBA (' + $name + '): ' + $_.Exception.Message) } }
function MB([long]$b) { return [math]::Round($b / 1MB, 1) }
function Maszk([string]$t) {
    if ($env:USERNAME -and $env:USERNAME.Length -ge 3) { $t = $t.Replace($env:USERNAME, '<felhasznalo>') }
    if ($env:COMPUTERNAME -and $env:COMPUTERNAME.Length -ge 3) { $t = $t.Replace($env:COMPUTERNAME, '<gep>') }
    $t = [regex]::Replace($t, '\b100\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '<ts-ip>')
    $t = [regex]::Replace($t, '[A-Za-z0-9-]+\.[A-Za-z0-9-]+\.ts\.net', '<nev>.ts.net')
    return $t
}
function Finish([string]$tag) {
    $txt = Maszk ($script:out -join "`r`n")
    $f = Join-Path $dir ('jelentes-alfred-win-' + $tag + '.txt')
    try { [System.IO.File]::WriteAllText($f, $txt, (New-Object System.Text.UTF8Encoding($true))) } catch { }
    try { Set-Clipboard -Value $txt } catch { }
    L ''
    L ('Kész. A jelentés a vágólapon van és a ' + (Split-Path $f -Leaf) + ' fájlban (felhasználónév, gépnév, Tailscale-cím és -név nélkül).')
    try { Stop-Transcript | Out-Null } catch { }
}
function Run([string]$exe, [string[]]$a = @(), [int]$timeoutSec = 120) {
    $o1 = [System.IO.Path]::GetTempFileName(); $o2 = [System.IO.Path]::GetTempFileName()
    $q = @($a | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } })
    $to = $false
    $p = $null
    if ($q.Count -gt 0) { $p = Start-Process -FilePath $exe -ArgumentList $q -NoNewWindow -PassThru -RedirectStandardOutput $o1 -RedirectStandardError $o2 }
    else { $p = Start-Process -FilePath $exe -NoNewWindow -PassThru -RedirectStandardOutput $o1 -RedirectStandardError $o2 }
    $null = $p.Handle
    if (-not $p.WaitForExit($timeoutSec * 1000)) { try { $p.Kill() } catch { }; $to = $true }
    $txt = ((Get-Content $o1 -Raw -Encoding UTF8 -ErrorAction SilentlyContinue) + "`n" + (Get-Content $o2 -Raw -Encoding UTF8 -ErrorAction SilentlyContinue)).Trim()
    Remove-Item $o1, $o2 -ErrorAction SilentlyContinue
    $code = -999; if (-not $to) { $code = $p.ExitCode }
    return @{ Code = $code; Text = $txt }
}
function FindTailscale {
    $c = Get-Command 'tailscale' -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    foreach ($p in @('C:\Program Files\Tailscale\tailscale.exe', 'C:\Program Files (x86)\Tailscale\tailscale.exe')) { if (Test-Path $p) { return $p } }
    return $null
}
function UsePortable {
    # M1.1: hordozhato.flag a program mellett → minden írható útvonal a meghajtóra (<meghajtó>\Alfred\...)
    if (-not (Test-Path (Join-Path $dir 'hordozhato.flag'))) { return $false }
    $q = Split-Path -Qualifier $dir; $b = Join-Path ($q + '\') 'Alfred'
    $env:ALFRED_HOME = Join-Path $b 'home'; $env:ALFRED_DATA = Join-Path $b 'data'; $env:OLLAMA_MODELS = Join-Path $b 'modellek'
    $env:ALFRED_OUT = Join-Path $b 'Kimenet'; $env:ALFRED_PROFILE = Join-Path $b 'profil'; $env:TEMP = Join-Path $b 'temp'; $env:TMP = $env:TEMP
    $env:ALFRED_PORTABLE = '1'
    foreach ($d in @($env:ALFRED_HOME, $env:ALFRED_DATA, $env:OLLAMA_MODELS, $env:ALFRED_OUT, $env:ALFRED_PROFILE, $env:TEMP)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null } }
    return $true
}
function EdgeProfile { if ($env:ALFRED_PROFILE) { return (Join-Path $env:ALFRED_PROFILE 'edge-profil') }; return (Join-Path $env:LOCALAPPDATA 'Alfred\edge-profil') }
function UseEnv {
    if (-not (UsePortable)) {
    $env:ALFRED_HOME = Join-Path $env:APPDATA 'Alfred'
    $env:ALFRED_DATA = Join-Path $env:LOCALAPPDATA 'Alfred\data'
    }
    foreach ($d in @($env:ALFRED_HOME, $env:ALFRED_DATA)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null } }
    $ts = FindTailscale
    if ($ts) { $env:PATH = (Split-Path $ts) + ';' + $env:PATH }
}
function EnsurePython {
    $py = Join-Path $pyDir 'python.exe'
    if (-not (Test-Path (Join-Path $app 'alfred\__init__.py'))) { throw 'Az app\alfred mappa hiányzik: a zip-et teljesen ki kell bontani.' }
    if (-not (Test-Path $py)) {
        $zip = Join-Path $dir 'python-embed.zip'
        $ok = $false
        foreach ($v in @('3.13.17')) {      # win-2.01: csak a rögzített SHA-256-tal ellenőrizhető verzió (components.lock.json)
            $url = 'https://www.python.org/ftp/python/' + $v + '/python-' + $v + '-embed-amd64.zip'
            L ('  Python letöltése: ' + $url)
            try { Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing -ErrorAction Stop; $ok = $true; $got = $v; break } catch { L ('  nem elérhető: ' + $v) }
        }
        if (-not $ok) { throw 'A beágyazott Python letöltése nem sikerült (internet kell az első alkalommal).' }
        $h = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash.ToLower()
        L ('  Python ' + $got + ' | ' + (MB (Get-Item $zip).Length) + ' MB | SHA-256: ' + $h)
        if ($h -ne '9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38') { Remove-Item $zip -Force; throw 'A letöltött Python SHA-256 értéke nem egyezik a várttal: leállok.' }
        Expand-Archive -Path $zip -DestinationPath $pyDir -Force
    }
    $pth = Get-ChildItem -Path $pyDir -Filter 'python3*._pth' | Select-Object -First 1
    if ($pth) {
        $want = @(($pth.BaseName + '.zip'), '.', '..\app')
        $cur = @(Get-Content $pth.FullName -ErrorAction SilentlyContinue)
        if (($cur -join '|') -ne ($want -join '|')) { [System.IO.File]::WriteAllText($pth.FullName, (($want -join "`r`n") + "`r`n"), (New-Object System.Text.UTF8Encoding($false))) }
    }
    return $py
}
function EdgePath {
    foreach ($c in @((Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'), (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe'))) { if (Test-Path $c) { return $c } }
    return $null
}
function TsInfo {
    $ts = FindTailscale
    if (-not $ts) { return $null }
    $r = Run $ts @('status', '--json') 20
    try { return ($r.Text | ConvertFrom-Json) } catch { return $null }
}

$start = Get-Date
L 'Alfréd 10.00 (win-10.00): mag + telefon + iroda + hang + tálca + Univerzum + Tervező + integrációk + megjött apu + tudástár + távfrissítés + Ultron + Jerome + mérések + visszaállítás + angol felület + mérleg + számlák + dokumentum-asszisztens + kutatás + hang 2.0 + új menü + áttekintés + hírtérkép + csempék + medve-logó + szokások és napló + időjárás, kapcsolatok, árfolyam, hírtérkép-csempék + új felület (10 téma, 8 főpont, HUD) + önellenőrzés + képernyő-kérdés, ébresztőszó, Nemotron + reggeli beszámoló+, körlevél, weboldal + teljes teszt egy paranccsal + fejlesztés hangból (Steve) + Mímir, a nagy tudástár + telefon egy ikonnal + Thor, négy figyelő, 26 új eszköz, koordinátor, eszközminőség-kapu + UI-zárás (márka, dizájnrendszer, témák, navigáció, telefon, kontroller, akadálymentesség, üres állapotok) + új főoldal (Áttekintés, telefonos Ma, napi jelentés, ügynök-sziget)'
L ('Időpont: ' + $start.ToString('yyyy-MM-dd HH:mm') + ' | mód: ' + $Mod)
$os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
if ($os) { L ('Windows: ' + $os.Caption + ' build ' + $os.BuildNumber) }

# =====================================================================================================
if ($Mod -eq 'Telepites') {
    Sec 'Tailscale telepítése és bejelentkezés (A51: a hivatalos oldalról, aláírás-ellenőrzéssel)'
    Safe 'telepites' {
        $ts = FindTailscale
        if ($ts) { L ('  A Tailscale már telepítve van: ' + (Run $ts @('version') 15).Text.Split("`n")[0]) }
        else {
            $f = Join-Path $dir 'tailscale-setup-latest.exe'
            $url = 'https://pkgs.tailscale.com/stable/tailscale-setup-latest.exe'
            L ('  Letöltés: ' + $url)
            Invoke-WebRequest -Uri $url -OutFile $f -UseBasicParsing -ErrorAction Stop
            $sig = Get-AuthenticodeSignature -FilePath $f
            L ('  Méret: ' + (MB (Get-Item $f).Length) + ' MB | SHA-256: ' + (Get-FileHash -Algorithm SHA256 -Path $f).Hash.ToLower())
            L ('  Aláírás: ' + $sig.Status + ' | aláíró: ' + $(if ($sig.SignerCertificate) { ($sig.SignerCertificate.Subject -split ',')[0] } else { 'nincs' }))
            if ($sig.Status -ne 'Valid' -or ($sig.SignerCertificate.Subject -notmatch 'Tailscale')) { L '  Az aláírás NEM érvényes vagy nem a Tailscale-é: a telepítést NEM indítom.'; return }
            L '  Aláírás rendben. A telepítő most elindul (egy UAC-kérdést kapsz: engedélyezd).'
            Start-Process -FilePath $f -Wait
            Start-Sleep -Seconds 3
            $ts = FindTailscale
            if (-not $ts) { L '  A telepítés után sem találom a tailscale.exe-t. Ha a telepítő hibát jelzett, küldd el a szöveget.'; return }
            L ('  Telepítve: ' + (Run $ts @('version') 15).Text.Split("`n")[0])
        }
        $gui = 'C:\Program Files\Tailscale\tailscale-ipn.exe'
        $inf = TsInfo
        if ((-not $inf) -or ($inf.BackendState -ne 'Running')) {
            L '  Bejelentkezés: kattints a tálca jobb oldalán a Tailscale ikonra (a ^ jel alatt lehet) -> "Log in", és lépj be UGYANAZZAL a fiókkal, mint az iPhone-on.'
            if (Test-Path $gui) { Start-Process -FilePath $gui -ErrorAction SilentlyContinue }
            for ($i = 0; $i -lt 60; $i++) { Start-Sleep -Seconds 3; $inf = TsInfo; if ($inf -and $inf.BackendState -eq 'Running') { break } }
        }
        if ($inf -and $inf.BackendState -eq 'Running') {
            L '  A Tailscale be van jelentkezve és fut.'
            try { Run $ts @('set', '--hostname=legion-go') 20 | Out-Null } catch { }
            $inf = TsInfo
            Write-Host ('  A gép neve a hálózaton (csak a konzolra írom): ' + $inf.Self.DNSName.TrimEnd('.'))
            $peers = @($inf.Peer.PSObject.Properties | ForEach-Object { $_.Value })
            L ('  Más eszközök a hálózatban: ' + $peers.Count + ' | ebből iOS: ' + @($peers | Where-Object { $_.OS -eq 'iOS' }).Count + ' | online: ' + @($peers | Where-Object { $_.Online }).Count)
            L '  Következő: a menüben 5 (telefon, HTTPS) vagy 6 (telefon, PIN).'
        } else { L '  A Tailscale még nem fut/nincs bejelentkezve (3 perc után feladtam). Jelentkezz be a tálcaikonról, és futtasd újra az 1-es pontot.' }
    }
    Finish 'telepites'
}

if ($Mod -eq 'TailscaleAllapot') {
    Sec 'Tailscale állapot'
    Safe 'allapot' {
        $ts = FindTailscale
        if (-not $ts) { L '  A Tailscale nincs telepítve (1-es pont).'; return }
        $inf = TsInfo
        if (-not $inf) { L '  Az állapot nem olvasható.'; return }
        L ('  Állapot: ' + $inf.BackendState)
        if ($inf.Self) { Write-Host ('  Név (csak a konzolra): ' + $inf.Self.DNSName.TrimEnd('.')) }
        $peers = @($inf.Peer.PSObject.Properties | ForEach-Object { $_.Value })
        L ('  Más eszközök: ' + $peers.Count + ' | iOS: ' + @($peers | Where-Object { $_.OS -eq 'iOS' }).Count + ' | online: ' + @($peers | Where-Object { $_.Online }).Count)
        $sv = Run $ts @('serve', 'status') 15
        L ('  Serve: ' + ($sv.Text -replace "`r?`n", ' / '))
    }
    Finish 'tailscale'
}

if ($Mod -eq 'Tesztek') {
    Sec 'A mag tesztjei a beágyazott Pythonnal (Linuxon: 486 zöld; K9)'
    Safe 'tesztek' {
        $py = EnsurePython
        UseEnv
        L ('  Python: ' + ((Run $py @('--version') 15).Text))
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        Push-Location $app
        try { $r = Run $py @('-m', 'unittest', 'discover', '-s', 'tests', '-t', '.') 600 } finally { Pop-Location }
        $sw.Stop()
        $lines = @($r.Text -split "`r?`n")
        $ran = @($lines | Where-Object { $_ -match '^Ran \d+ tests' } | Select-Object -Last 1)
        $res = @($lines | Where-Object { $_ -match '^(OK|FAILED)' } | Select-Object -Last 1)
        L ('  ' + $ran + ' | ' + $res + ' | ' + [math]::Round($sw.Elapsed.TotalSeconds) + ' mp | kilépési kód: ' + $r.Code)
        Sec 'Platform-réteg önteszt (DPAPI, energia, memória, felhasználói állapot)'
        $wp = Run $py @('-m', 'alfred', '--winport-teszt') 60
        foreach ($ln in ($wp.Text -split "`r?`n")) { if ($ln.Trim()) { L ('  ' + $ln.TrimEnd()) } }
        $bad = @($lines | Where-Object { $_ -match '^(FAIL|ERROR): ' } | Select-Object -First 40)
        if ($bad.Count -gt 0) { L ('  Hibás tesztek (' + $bad.Count + ' db, legfeljebb 40):'); foreach ($b in $bad) { L ('    ' + $b) } }
        $tb = @($lines | Where-Object { $_ -match 'Error|Traceback' } | Select-Object -First 12)
        if ($bad.Count -gt 0) { foreach ($t in $tb) { L ('    > ' + $t) } }
    }
    Finish 'tesztek'
}

if ($Mod -eq 'Onellenorzes') {
    Sec 'Önellenőrzés: minden eszköz, minden ügynök, ügynökök közti kommunikáció (homokozóban, a valódi adatokhoz nem nyúl)'
    Safe 'onellenorzes' {
        $py = EnsurePython
        UseEnv
        Push-Location $app
        try { $r = Run $py @('-m', 'alfred.selfcheck') 600 } finally { Pop-Location }
        foreach ($ln in ($r.Text -split "`r?`n")) { if ($ln.Trim() -and $ln -notmatch '^\s+\d+/\d+ parancs') { L ('  ' + $ln.TrimEnd()) } }
        L ('  kilépési kód: ' + $r.Code + ' (0 = nincs HIBA)')
    }
    Finish 'onellenorzes'
}

if ($Mod -eq 'TeljesTeszt') {
    Sec 'Teljes teszt egy paranccsal: tesztcsomag + önellenőrzés + rendszerellenőrzés + a TESZTKARTYA kézi pontjai'
    Safe 'teljesteszt' {
        $py = EnsurePython
        UseEnv
        L ('  Python: ' + ((Run $py @('--version') 15).Text))
        Push-Location $app
        try { $r = Run $py @('-m', 'alfred.fulltest') 2400 } finally { Pop-Location }
        foreach ($ln in ($r.Text -split "`r?`n")) { if ($ln.Trim()) { L ('  ' + $ln.TrimEnd()) } }
        Sec 'Platform-réteg önteszt (DPAPI, energia, memória, felhasználói állapot)'
        $wp = Run $py @('-m', 'alfred', '--winport-teszt') 60
        foreach ($ln in ($wp.Text -split "`r?`n")) { if ($ln.Trim()) { L ('  ' + $ln.TrimEnd()) } }
        L ''
        if ($r.Code -eq 0) { L '  EREDMÉNY: RENDBEN (0). Most a fenti kézi pontokat próbáld ki.' } else { L ('  EREDMÉNY: HIBA (' + $r.Code + '). A jelentést küldd el a Claude Code-munkamenetnek.') }
    }
    Finish 'teljes-teszt'
}

if ($Mod -eq 'TelefonKapcsolat') {
    try { Stop-Transcript | Out-Null } catch { }            # a PIN ne kerüljön az átirat-naplóba
    Sec 'Telefon csatlakoztatása: Tailscale → HTTPS (Serve) → Alfréd → friss PIN (8.07)'
    $script:cim = ''
    Safe 'telefon' {
        $py = EnsurePython
        UseEnv
        $cim = ''
        for ($k = 1; $k -le 6; $k++) {
            Push-Location $app
            try { $r = Run $py @('-m', 'alfred.phonelink') 90 } finally { Pop-Location }
            foreach ($ln in ($r.Text -split "`r?`n")) { if ($ln.Trim() -and $ln -notmatch '^CIM=') { L ('  ' + $ln.TrimEnd()) } elseif ($ln -match '^CIM=(.+)$') { $cim = $Matches[1].Trim() } }
            if ($r.Code -eq 0) { break }
            if ($r.Code -eq 3) {
                $ans = Read-Host '  Telepítsem most a Tailscale-t a hivatalos oldalról (aláírás-ellenőrzéssel)? (i/n)'
                if ($ans -ne 'i') { L '  Kihagyva. Később: menü 1.'; break }
                & powershell -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath -Mod Telepites
                continue
            }
            if ($r.Code -eq 4) {
                $gui = 'C:\Program Files\Tailscale\tailscale-ipn.exe'
                if (Test-Path $gui) { Start-Process -FilePath $gui -ErrorAction SilentlyContinue }
                L '  Kattints a tálcán a Tailscale ikonra (a ^ jel alatt lehet) → "Log in" / "Connect", UGYANAZZAL a fiókkal, mint az iPhone-on.'
                L '  Várok, amíg bekapcsol (legfeljebb 3 perc)…'
                $ts = FindTailscale
                for ($i = 0; $i -lt 60; $i++) { Start-Sleep -Seconds 3; $inf = TsInfo; if ($inf -and $inf.BackendState -eq 'Running') { break } }
                continue
            }
            if ($r.Code -eq 5) {
                $lnk = ([regex]::Match($r.Text, 'https://login\.tailscale\.com\S*')).Value
                if ($lnk) { Start-Process $lnk }
                Read-Host '  A böngészőben kapcsold be a HTTPS-t (Enable HTTPS), majd nyomj Entert ide'
                continue
            }
            if ($r.Code -eq 6) {
                L '  Elindítom az Alfrédot a háttérben (tálca)…'
                $vbs = Join-Path $dir 'inditas-alfred.vbs'
                if (Test-Path $vbs) { Start-Process -FilePath (Join-Path $env:WINDIR 'System32\wscript.exe') -ArgumentList @(('"' + $vbs + '"'), '-NoWindow') }
                $tf = Join-Path $env:ALFRED_HOME 'web.token'
                for ($i = 0; $i -lt 30; $i++) { Start-Sleep -Seconds 3; try { if (Test-Path $tf) { Invoke-RestMethod -Uri 'http://127.0.0.1:8787/api/state' -Headers @{ Authorization = ('Bearer ' + (Get-Content $tf -Raw).Trim()) } -TimeoutSec 3 | Out-Null; break } } catch { } }
                continue
            }
            break
        }
        $script:cim = $cim
        if ($cim) { L ''; L '  A PIN-t nem írom a jelentésbe – csak ebben az ablakban látszik.' }
        else { L '  A telefonos csatlakozás nem lett kész – a fenti pontnál akadt el.' }
    }
    $keep = @($script:out | Where-Object { $_ -notmatch 'PIN:' }); $script:out.Clear(); foreach ($x in $keep) { [void]$script:out.Add($x) }
    Finish 'telefon'
    if ($script:cim) { try { Set-Clipboard -Value $script:cim; Write-Host ('A CÍM a vágólapon van (Ctrl+V): ' + $script:cim) } catch { } }
}

if ($Mod -eq 'Ellenorzes') {
    Sec 'Alfréd rendszerellenőrzés (--check)'
    Safe 'check' {
        $py = EnsurePython
        UseEnv
        $r = Run $py @('-m', 'alfred', '--check', '--gyors', '--model', $Modell) 180
        foreach ($ln in ($r.Text -split "`r?`n")) { if ($ln.Trim()) { L ('  ' + $ln) } }
        L ('  kilépési kód: ' + $r.Code)
        Sec ('Modell-diagnosztika: ' + $Modell + ' (miért angol gondolkodás-szöveg a válaszban?)')
        $ol = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
        if (-not (Test-Path $ol)) { $c = Get-Command 'ollama' -ErrorAction SilentlyContinue; if ($c) { $ol = $c.Source } else { $ol = $null } }
        if ($ol) {
            $sh = Run $ol @('show', $Modell) 30
            foreach ($ln in ($sh.Text -split "`r?`n")) { if ($ln.Trim()) { L ('  ' + $ln.TrimEnd()) } }
            $ls = Run $ol @('list') 30
            foreach ($ln in ($ls.Text -split "`r?`n")) { if ($ln.Trim()) { L ('  ' + $ln.TrimEnd()) } }
        } else { L '  az ollama.exe nem található' }
        foreach ($th in @('false', 'nincs')) {
            try {
                $tp = ''; if ($th -eq 'false') { $tp = ',"think":false' }
                $body = '{"model":"' + $Modell + '","stream":false' + $tp + ',"options":{"num_predict":80},"messages":[{"role":"user","content":"Válaszolj egy rövid magyar mondattal: mennyi 2+2?"}]}'
                $w = Invoke-WebRequest -Uri 'http://127.0.0.1:11434/api/chat' -Method Post -Body ([System.Text.Encoding]::UTF8.GetBytes($body)) -ContentType 'application/json; charset=utf-8' -UseBasicParsing -TimeoutSec 180
                $ms = New-Object System.IO.MemoryStream; $w.RawContentStream.CopyTo($ms)
                $j = ([System.Text.Encoding]::UTF8.GetString($ms.ToArray())) | ConvertFrom-Json
                $c = '' + $j.message.content; $t = '' + $j.message.thinking
                L ('  think=' + $th + ' | content: ' + $c.Substring(0, [Math]::Min(120, $c.Length)).Replace("`n", ' ') + ' | thinking mező hossza: ' + $t.Length + ' | eval: ' + [math]::Round($j.eval_count / ($j.eval_duration / 1e9), 1) + ' tok/s')
            } catch { L ('  think=' + $th + ' hiba: ' + $_.Exception.Message) }
        }
    }
    Finish 'ellenorzes'
}

if ($Mod -eq 'OllamaIGPU') {
    Sec 'Ollama: az integrált GPU bekapcsolása (A49: 4B 30 tok/s a CPU 19,6 helyett)'
    Safe 'igpu' {
        L '  Beállítom a felhasználói környezeti változókat: OLLAMA_VULKAN=1 és OLLAMA_IGPU_ENABLE=1 (visszavonás: Rendszer > Speciális > Környezeti változók: töröld a két változót).'
        [Environment]::SetEnvironmentVariable('OLLAMA_VULKAN', '1', 'User')
        [Environment]::SetEnvironmentVariable('OLLAMA_IGPU_ENABLE', '1', 'User')
        $env:OLLAMA_VULKAN = '1'; $env:OLLAMA_IGPU_ENABLE = '1'
        Get-Process -Name 'ollama app', 'ollama', 'ollama_llama_server' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
        $app1 = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama app.exe'
        $cli = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
        if (Test-Path $app1) { Start-Process -FilePath $app1 } elseif (Test-Path $cli) { Start-Process -FilePath $cli -ArgumentList 'serve' -WindowStyle Hidden }
        $up = $false
        for ($i = 0; $i -lt 30; $i++) { try { Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 2 | Out-Null; $up = $true; break } catch { Start-Sleep -Seconds 1 } }
        if (-not $up) { L '  Az Ollama nem indult újra. Indítsd el kézzel a Start menüből, majd futtasd újra.'; return }
        try {
            $body = '{"model":"' + $Modell + '","prompt":"Szia","stream":false,"options":{"num_predict":2}}'
            Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/generate' -Method Post -Body ([System.Text.Encoding]::UTF8.GetBytes($body)) -ContentType 'application/json; charset=utf-8' -TimeoutSec 180 | Out-Null
            $ps = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/ps' -TimeoutSec 10
            foreach ($m in @($ps.models)) { $pct = 0; if ($m.size -gt 0) { $pct = [math]::Round(100 * $m.size_vram / $m.size) }; L ('  Betöltött modell: ' + $m.name + ' | GPU-memória aránya: ' + $pct + '%') }
        } catch { L ('  A próba-betöltés nem sikerült: ' + $_.Exception.Message) }
    }
    Finish 'igpu'
}

# ---- W6: hang telepítése (whisper.cpp + Piper) – csak a kiadó által közzétett SHA-256-tal egyező fájl kerül fel ----------
function GhAsset([string]$repo, [string]$tag, [string]$name) {
    $u = 'https://api.github.com/repos/' + $repo + '/releases/' + $(if ($tag) { 'tags/' + $tag } else { 'latest' })
    $rel = Invoke-RestMethod -Uri $u -Headers @{ 'Accept' = 'application/vnd.github+json'; 'User-Agent' = 'alfred-setup' } -TimeoutSec 30
    $a = @($rel.assets | Where-Object { $_.name -eq $name }) | Select-Object -First 1
    if (-not $a) { throw ('a kiadásban nincs ilyen fájl: ' + $name + ' (' + $repo + ' ' + $rel.tag_name + ')') }
    $sha = $null; if ($a.digest -and $a.digest -like 'sha256:*') { $sha = $a.digest.Substring(7).ToLower() }
    return @{ url = $a.browser_download_url; sha = $sha; tag = $rel.tag_name; size = $a.size }
}
function GhWinAsset([string]$repo, [string[]]$prefer) {
    # 3.05: a legújabb kiadásban nem mindig van Windows-csomag (pl. whisper.cpp v1.9.6) -> a legutóbbi 15 kiadásból
    # a legújabb olyat választjuk, amelyben van a preferált nevű, SHA-256-tal közzétett x64-es fájl
    $rels = Invoke-RestMethod -Uri ('https://api.github.com/repos/' + $repo + '/releases?per_page=15') -Headers @{ 'Accept' = 'application/vnd.github+json'; 'User-Agent' = 'alfred-setup' } -TimeoutSec 30
    $seen = @()
    foreach ($rel in @($rels | Where-Object { -not $_.draft -and -not $_.prerelease })) {
        foreach ($n in $prefer) {
            $a = @($rel.assets | Where-Object { $_.name -eq $n }) | Select-Object -First 1
            if ($a -and $a.digest -and $a.digest -like 'sha256:*') {
                return @{ url = $a.browser_download_url; sha = $a.digest.Substring(7).ToLower(); tag = $rel.tag_name; name = $a.name }
            }
        }
        $seen += ($rel.tag_name + ': ' + ((@($rel.assets | ForEach-Object { $_.name }) | Select-Object -First 8) -join ', '))
    }
    L '  A megnézett kiadások fájljai:'
    foreach ($x in ($seen | Select-Object -First 5)) { L ('    ' + $x) }
    throw ('egyik kiadásban sincs ellenőrizhető Windows-csomag (' + ($prefer -join ' / ') + ')')
}
function HfSha([string]$repo, [string]$dirPath, [string]$name) {
    $u = 'https://huggingface.co/api/models/' + $repo + '/tree/main' + $(if ($dirPath) { '/' + $dirPath } else { '' })
    $items = Invoke-RestMethod -Uri $u -TimeoutSec 30
    $it = @($items | Where-Object { $_.path -eq ((@($dirPath, $name) | Where-Object { $_ }) -join '/') }) | Select-Object -First 1
    if (-not $it) { throw ('a Hugging Face-tárban nincs ilyen fájl: ' + $name) }
    if ($it.lfs -and $it.lfs.oid) { return @{ kind = 'sha256'; v = $it.lfs.oid.ToLower() } }
    return @{ kind = 'gitsha1'; v = $it.oid.ToLower() }
}
function GitBlobSha1([string]$path) {
    $b = [System.IO.File]::ReadAllBytes($path)
    $hdr = [System.Text.Encoding]::ASCII.GetBytes('blob ' + $b.Length + [char]0)
    $sha = [System.Security.Cryptography.SHA1]::Create()
    $all = New-Object byte[] ($hdr.Length + $b.Length); [Array]::Copy($hdr, $all, $hdr.Length); [Array]::Copy($b, 0, $all, $hdr.Length, $b.Length)
    return (($sha.ComputeHash($all) | ForEach-Object { $_.ToString('x2') }) -join '')
}
function GetVerified([string]$url, [string]$out, $expect) {
    L ('  letöltés: ' + $url)
    Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing -ErrorAction Stop
    if ($expect.kind -eq 'gitsha1') { $h = GitBlobSha1 $out } else { $h = (Get-FileHash -Algorithm SHA256 -Path $out).Hash.ToLower() }
    L ('    ' + (MB (Get-Item $out).Length) + ' MB | ' + $expect.kind + ': ' + $h)
    if ($h -ne $expect.v) { Remove-Item $out -Force; throw ('ellenőrzőösszeg-eltérés: ' + (Split-Path $out -Leaf) + ' – leállok, semmi nem került fel') }
}
if ($Mod -eq 'Hang') {
    Sec 'Hang telepítése (W6: whisper.cpp + Piper, helyben)'
    UseEnv
    $hb = Join-Path $env:ALFRED_HOME 'hang'
    $tmp = Join-Path $env:TEMP ('alfred-hang-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
    New-Item -ItemType Directory -Path $tmp -Force | Out-Null
    Safe 'beszédfelismerés' {
        $wa = GhWinAsset 'ggml-org/whisper.cpp' @('whisper-bin-x64.zip', 'whisper-blas-bin-x64.zip')
        L ('  whisper.cpp ' + $wa.tag + ' (' + $wa.name + ')')
        $z = Join-Path $tmp 'whisper.zip'; GetVerified $wa.url $z @{ kind = 'sha256'; v = $wa.sha }
        $wd = Join-Path $hb 'whisper'; if (Test-Path $wd) { Remove-Item $wd -Recurse -Force }
        Expand-Archive -Path $z -DestinationPath $wd -Force
        $mdl = 'ggml-small-q5_1.bin'
        $ms = HfSha 'ggerganov/whisper.cpp' '' $mdl
        $md = Join-Path $hb 'models'; New-Item -ItemType Directory -Path $md -Force | Out-Null
        $mp = Join-Path $md $mdl
        if (-not (Test-Path $mp) -or ((Get-FileHash -Algorithm SHA256 -Path $mp).Hash.ToLower() -ne $ms.v)) {
            GetVerified ('https://huggingface.co/ggerganov/whisper.cpp/resolve/main/' + $mdl) (Join-Path $tmp $mdl) $ms
            Move-Item (Join-Path $tmp $mdl) $mp -Force
        } else { L ('  a modell már megvan és ép: ' + $mdl) }
        $cli = Get-ChildItem -Path $wd -Recurse -Filter 'whisper-cli.exe' | Select-Object -First 1
        if (-not $cli) { throw 'a whisper-cli.exe nincs a csomagban' }
        L ('  KÉSZ: ' + $cli.FullName)
    }
    Safe 'felolvasás' {
        $pexe = Get-ChildItem -Path (Join-Path $hb 'piper') -Recurse -Filter 'piper.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($pexe -and (Test-Path (Join-Path $hb 'voices\hu_HU-anna-medium.onnx')) -and (Test-Path (Join-Path $hb 'voices\hu_HU-anna-medium.onnx.json'))) {
            L ('  A felolvasás már telepítve van (' + $pexe.FullName + '), kihagyom.'); return
        }
        $pa = GhAsset 'rhasspy/piper' '2023.11.14-2' 'piper_windows_amd64.zip'
        $z = Join-Path $tmp 'piper.zip'
        if ($pa.sha) { GetVerified $pa.url $z @{ kind = 'sha256'; v = $pa.sha } }
        else {
            L '  A Piper-kiadás (2023) nem közöl SHA-256-ot. Letöltöm, megmutatom az ellenőrzőösszegét, és csak a beleegyezéseddel telepítem.'
            Invoke-WebRequest -Uri $pa.url -OutFile $z -UseBasicParsing -ErrorAction Stop
            $h = (Get-FileHash -Algorithm SHA256 -Path $z).Hash.ToLower()
            L ('    SHA-256: ' + $h)
            $ans = Read-Host '  Telepítsem? (i/n)'
            if ($ans -ne 'i') { throw 'kihagyva a kérésedre' }
            L ('  elfogadva (első használatkor rögzített érték): ' + $h)
            Set-Content -Path (Join-Path $hb 'piper.sha256') -Value $h -Encoding ASCII
        }
        $pd = Join-Path $hb 'piper'; if (Test-Path $pd) { Remove-Item $pd -Recurse -Force }
        Expand-Archive -Path $z -DestinationPath $pd -Force
        $vd = Join-Path $hb 'voices'; New-Item -ItemType Directory -Path $vd -Force | Out-Null
        $vp = 'hu/hu_HU/anna/medium'
        foreach ($f in @('hu_HU-anna-medium.onnx', 'hu_HU-anna-medium.onnx.json')) {
            $e = HfSha 'rhasspy/piper-voices' $vp $f
            GetVerified ('https://huggingface.co/rhasspy/piper-voices/resolve/main/' + $vp + '/' + $f) (Join-Path $tmp $f) $e
            Move-Item (Join-Path $tmp $f) (Join-Path $vd $f) -Force
        }
        L '  KÉSZ: Piper + magyar hang (anna, CC0). A Piper GPL-licencű: külön folyamatként fut.'
    }
    Safe 'további magyar hangok (W11: hangválasztás a Gépházban)' {
        $vd = Join-Path $hb 'voices'; New-Item -ItemType Directory -Path $vd -Force | Out-Null
        foreach ($nm in @('berta', 'imre')) {
            $vp = 'hu/hu_HU/' + $nm + '/medium'
            foreach ($f in @(('hu_HU-' + $nm + '-medium.onnx'), ('hu_HU-' + $nm + '-medium.onnx.json'))) {
                if (Test-Path (Join-Path $vd $f)) { continue }
                try {
                    $e = HfSha 'rhasspy/piper-voices' $vp $f
                    GetVerified ('https://huggingface.co/rhasspy/piper-voices/resolve/main/' + $vp + '/' + $f) (Join-Path $tmp $f) $e
                    Move-Item (Join-Path $tmp $f) (Join-Path $vd $f) -Force
                } catch { L ('  ' + $f + ': nem elérhető (' + $_.Exception.Message + '), kihagyom.') }
            }
        }
        L ('  Hangok: ' + ((Get-ChildItem -Path $vd -Filter '*.onnx' | ForEach-Object { $_.BaseName }) -join ', '))
    }
    Safe 'Telegram-hangjegyzet (ffmpeg)' {
        $fd = Join-Path $hb 'ffmpeg'
        if (Get-ChildItem -Path $fd -Recurse -Filter 'ffmpeg.exe' -ErrorAction SilentlyContinue | Select-Object -First 1) { L '  Az ffmpeg már megvan, kihagyom.'; return }
        $u = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'
        $sha = ((Invoke-WebRequest -Uri ($u + '.sha256') -UseBasicParsing -ErrorAction Stop).Content.Trim() -split '\s+')[0].ToLower()
        if ($sha -notmatch '^[0-9a-f]{64}$') { throw 'a közzétett SHA-256 nem olvasható' }
        $z = Join-Path $tmp 'ffmpeg.zip'; GetVerified $u $z @{ kind = 'sha256'; v = $sha }
        if (Test-Path $fd) { Remove-Item $fd -Recurse -Force }
        Expand-Archive -Path $z -DestinationPath $fd -Force
        L '  KÉSZ: ffmpeg (GPL; külön folyamatként fut, csak a Telegram-hangjegyzet átalakításához).'
    }
    try { Remove-Item $tmp -Recurse -Force } catch { }
    L ''
    L 'Az Alfréd következő indításakor a chat mellett megjelenik a mikrofon gomb (nyomva tartva beszélsz; F9 ugyanez).'
    L 'Telefonon a mikrofonhoz HTTPS kell: az 5-ös pont (Tailscale Serve).'
    Finish 'hang'
}

# ---- W4.1: a frissítő (C:\Alfred\frissites.ps1) cseréje a csomagban lévő újabbra (1.04: leállítja a háttérben futó Alfrédot)
if ($Mod -eq 'FrissitoFrissites') {
    Sec 'Frissítő frissítése'
    $root = Split-Path -Parent $dir
    $cel = Join-Path $root 'frissites.ps1'
    if (-not (Test-Path $cel)) { L ('  Nem találom a frissítőt itt: ' + $root + ' (a csomag nem a C:\Alfred\aktualis mappából fut?)') }
    else {
        $old = (Select-String -Path $cel -Pattern 'frissito-(\d+\.\d+)' | Select-Object -First 1).Matches[0].Groups[1].Value
        Copy-Item -Path (Join-Path $dir 'frissito\frissites.ps1') -Destination $cel -Force
        Copy-Item -Path (Join-Path $dir 'frissito\frissites.cmd') -Destination (Join-Path $root 'frissites.cmd') -Force
        $new = (Select-String -Path $cel -Pattern 'frissito-(\d+\.\d+)' | Select-Object -First 1).Matches[0].Groups[1].Value
        L ('  Frissítő: ' + $old + ' -> ' + $new + ' (' + $cel + ')')
    }
    Finish 'frissito'
}

# ---- W4.3: diagnosztikai csomag (adat és titok nélkül) és eltávolítás
if ($Mod -eq 'Diagnosztika') {
    Sec 'Diagnosztikai csomag'
    Safe 'diagnosztika' {
        $py = EnsurePython; UseEnv
        Push-Location $app
        try { $r = Run $py @('-m', 'alfred', '--diagnosztika') 180 } finally { Pop-Location }
        L ($r.Text.Trim())
        L '  Nézd át, mielőtt elküldöd: adatbázis, jegyzet, levél, token és jelszó nincs benne.'
    }
    Finish 'diagnosztika'
}
if ($Mod -eq 'Eltavolitas') {
    Sec 'Eltávolítás'
    UseEnv
    $tf = Join-Path $env:ALFRED_HOME 'web.token'
    if (Test-Path $tf) {
        try { Invoke-RestMethod -Uri 'http://127.0.0.1:8787/api/shell/quit' -Headers @{ Authorization = ('Bearer ' + (Get-Content $tf -Raw).Trim()) } -Method Post -Body '{}' -ContentType 'application/json' -TimeoutSec 5 | Out-Null; L '  A futó Alfréd mentéssel leállt.'; Start-Sleep -Seconds 3 } catch { }
    }
    foreach ($l in @((Join-Path ([Environment]::GetFolderPath('Startup')) 'Alfred.lnk'), (Join-Path ([Environment]::GetFolderPath('Programs')) 'Alfred.lnk'), (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Alfréd.lnk'), (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Alfréd frissítése.lnk'), (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Alfréd – telefon.lnk'))) {
        if (Test-Path $l) { Remove-Item $l -Force; L ('  Parancsikon törölve: ' + $l) }
    }
    $ep = EdgeProfile
    if (Test-Path $ep) { try { Remove-Item $ep -Recurse -Force; L '  Az Alfréd Edge-profilja törölve.' } catch { L '  Az Edge-profil most nem törölhető (nyitva van az ablak?).' } }
    L ''
    L ('  Az adataid (jegyzetek, teendők, beállítások, mentések) MEGMARADTAK: ' + $env:ALFRED_HOME + ' és ' + (Split-Path $env:ALFRED_DATA))
    $v = Read-Host '  Ha ezeket is törölni akarod, írd be pontosan: TORLES (bármi más: megtartom)'
    if ($v -ceq 'TORLES') {
        foreach ($d in @($env:ALFRED_HOME, (Split-Path $env:ALFRED_DATA))) { if (Test-Path $d) { Remove-Item $d -Recurse -Force; L ('  Törölve: ' + $d) } }
    } else { L '  Az adatok megmaradtak.' }
    L ('  A programmappát (' + (Split-Path -Parent $dir) + ') ezután kézzel törölheted (ez az ablak még onnan fut).')
    Finish 'eltavolitas'
}

# ---- W3.4: Kiwix (offline tudásbázis-kiszolgáló) letöltése – a kiadó által közzétett .sha256-tal ellenőrizve
# ---- W11: Steve kódmodellje (Ollama, helyben)
if ($Mod -eq 'Indulas' -or $Mod -eq 'IndulasVissza') {
    # W12: bejelentkezéskor csak az Alfréd induljon. Nem töröl semmit: a Windows „Letiltás” jelzőjét állítja
    # (ugyanazt, amit a Feladatkezelő), és a kikapcsolt elemek listáját elmenti – az IndulasVissza ebből kapcsol vissza.
    Sec 'Indítási lista (bejelentkezéskor induló programok)'
    $keep = 'Alfred|SecurityHealth|Legion|desktop\.ini'
    $sa = '\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved'
    $offB = [byte[]](3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0); $onB = [byte[]](2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    $dataDir = $env:ALFRED_DATA; if (-not $dataDir) { $dataDir = Join-Path $env:LOCALAPPDATA 'Alfred\data' }; New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
    $listF = Join-Path $dataDir 'indulas-kikapcsolt.json'
    $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if ($Mod -eq 'IndulasVissza') {
        Safe 'vissza' {
            if (-not (Test-Path $listF)) { L '  Nincs mit visszaállítani (az Alfréd nem kapcsolt ki semmit).'; return }
            $n = 0
            foreach ($e in @(Get-Content $listF -Raw -Encoding UTF8 | ConvertFrom-Json)) {
                try { New-ItemProperty -Path ($e.hive + ':' + $sa + '\' + $e.sub) -Name $e.name -Value $onB -PropertyType Binary -Force -ErrorAction Stop | Out-Null; L ('  visszakapcsolva: ' + $e.name); $n++ }
                catch { L ('  nem sikerült: ' + $e.name + ' (' + $e.hive + ' – rendszergazdaként futtasd)') }
            }
            L ('  KÉSZ: ' + $n + ' elem visszakapcsolva. A következő bejelentkezéskor újra indulnak.')
        }
        Finish 'indulas-vissza'
        exit 0
    }
    Safe 'indulas' {
        $mentes = Join-Path $dataDir ('indulas-mentes-' + (Get-Date).ToString('yyyyMMdd-HHmm'))
        New-Item -ItemType Directory -Force -Path $mentes | Out-Null
        & reg.exe export ('HKCU' + $sa) (Join-Path $mentes 'hkcu.reg') /y 2>$null | Out-Null
        & reg.exe export ('HKLM' + $sa) (Join-Path $mentes 'hklm.reg') /y 2>$null | Out-Null
        L ('  Mentés: ' + $mentes)
        $done = @(); if (Test-Path $listF) { try { $done = @(Get-Content $listF -Raw -Encoding UTF8 | ConvertFrom-Json) } catch { $done = @() } }
        function Off([string]$hive, [string]$sub, $names) {
            foreach ($n in @($names)) {
                if (-not $n) { continue }
                if ($n -match $keep) { L ('  marad: ' + $n); continue }
                if ($hive -eq 'HKLM' -and -not $admin) { L ('  KIHAGYVA (rendszergazda kell): ' + $n); continue }
                $k = $hive + ':' + $sa + '\' + $sub
                try {
                    if (-not (Test-Path $k)) { New-Item -Path $k -Force | Out-Null }
                    New-ItemProperty -Path $k -Name $n -Value $offB -PropertyType Binary -Force -ErrorAction Stop | Out-Null
                    L ('  kikapcsolva: ' + $n)
                    if (-not ($script:done | Where-Object { $_.hive -eq $hive -and $_.sub -eq $sub -and $_.name -eq $n })) { $script:done += [pscustomobject]@{ hive = $hive; sub = $sub; name = $n } }
                } catch { L ('  nem sikerült: ' + $n + ' (' + $_.Exception.Message + ')') }
            }
        }
        $script:done = $done
        foreach ($h in 'HKCU', 'HKLM') {
            $r = Get-Item ($h + ':\Software\Microsoft\Windows\CurrentVersion\Run') -ErrorAction SilentlyContinue; if ($r) { Off $h 'Run' $r.Property }
            $r = Get-Item ($h + ':\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run') -ErrorAction SilentlyContinue; if ($r) { Off $h 'Run32' $r.Property }
        }
        Off 'HKCU' 'StartupFolder' (Get-ChildItem ([Environment]::GetFolderPath('Startup')) -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
        Off 'HKLM' 'StartupFolder' (Get-ChildItem ([Environment]::GetFolderPath('CommonStartup')) -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
        ConvertTo-Json -InputObject @($script:done) -Depth 3 | Set-Content -Path $listF -Encoding UTF8
        # az Alfréd önindítója (tálca, ablak nélkül) – ha még nincs
        $lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Alfred.lnk'
        if (-not (Test-Path $lnk)) {
            $ws = New-Object -ComObject WScript.Shell; $l = $ws.CreateShortcut($lnk)
            $l.TargetPath = Join-Path $env:WINDIR 'System32\wscript.exe'; $l.Arguments = '"' + (Join-Path $PSScriptRoot 'inditas-alfred.vbs') + '" -NoWindow'
            $l.WorkingDirectory = [IO.Path]::GetTempPath(); $l.Description = 'Alfréd – helyi asszisztens'; $l.Save()
            L '  Az Alfréd önindítója létrehozva.'
        } else { L '  Az Alfréd önindítója megvan.' }
        L ''
        L '  Bejelentkezéskor induló ütemezett feladatok (ezeket NEM kapcsoltam ki – ha valamelyik nem kell: schtasks /Change /TN "<név>" /DISABLE):'
        try {
            Get-ScheduledTask -ErrorAction Stop | Where-Object { $_.State -ne 'Disabled' -and $_.TaskPath -notlike '\Microsoft\*' -and ($_.Triggers | Where-Object { $_.CimClass.CimClassName -eq 'MSFT_TaskLogonTrigger' }) } |
                ForEach-Object { L ('    ' + $_.TaskPath + $_.TaskName) }
        } catch { L '    (nem listázható)' }
        L ''
        if (-not $admin) { L '  Megjegyzés: a gépszintű (HKLM) elemekhez futtasd a menüt rendszergazdaként (jobb klikk → Futtatás rendszergazdaként).' }
        L '  Marad: Alfréd, Windows biztonság, Legion Space. Az Ollamát a „megjött apu” indítja el.'
        L '  Ellenőrzés újraindítás után: Gépház (Windows) → Alkalmazások → Indítás  (start ms-settings:startupapps)'
        L '  Visszaállítás: menu.cmd → J'
    }
    Finish 'indulas'
}
if ($Mod -eq 'Kodmodell') {
    Sec 'Steve kódmodelljének telepítése (Ollama)'
    Safe 'kodmodell' {
        $cli = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
        if (-not (Test-Path $cli)) { $c = Get-Command ollama -ErrorAction SilentlyContinue; if ($c) { $cli = $c.Source } else { throw 'az Ollama nincs telepítve (menu 1 / ollama.com)' } }
        $m = 'qwen2.5-coder:3b'
        L ('  ' + $m + ' letöltése (kb. 2 GB; az Ollama ellenőrzi a rétegek SHA-256-át)…')
        & $cli pull $m
        if ($LASTEXITCODE -ne 0) { throw ('ollama pull hiba: ' + $LASTEXITCODE) }
        L '  KÉSZ. Steve ezt használja (Gépház → Beállítások: steve.model; nagyobb: qwen2.5-coder:7b, ha van elég RAM).'
    }
    Finish 'kodmodell'
}
if ($Mod -eq 'Beagyazo') {
    Sec 'A tudástár beágyazó modellje (bge-m3, Ollama)'
    Safe 'beagyazo' {
        $cli = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
        if (-not (Test-Path $cli)) { $c = Get-Command ollama -ErrorAction SilentlyContinue; if ($c) { $cli = $c.Source } else { throw 'az Ollama nincs telepítve (menu 1 / ollama.com)' } }
        $m = 'bge-m3'
        L ('  ' + $m + ' letöltése (kb. 1,2 GB; az Ollama ellenőrzi a rétegek SHA-256-át)…')
        & $cli pull $m
        if ($LASTEXITCODE -ne 0) { throw ('ollama pull hiba: ' + $LASTEXITCODE) }
        L '  KÉSZ. A DocOps szemantikus keresése ezt használja (Gépház → Beállítások: kb.embed_model). Mondd: „indexeld újra a tudástárat”.'
    }
    Finish 'beagyazo'
}
if ($Mod -eq 'Kepmodell') {
    # 5.0: helyi képmodell (Jarvis: „mi van ezen a képen: …”) – a képen lévő szöveg adat, a modellnek nincs eszköze
    Sec 'Képmodell telepítése (qwen2.5vl, Ollama)'
    Safe 'kepmodell' {
        $cli = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
        if (-not (Test-Path $cli)) { $c = Get-Command ollama -ErrorAction SilentlyContinue; if ($c) { $cli = $c.Source } else { throw 'az Ollama nincs telepítve (menu 1 / ollama.com)' } }
        $m = 'qwen2.5vl:7b'
        L ('  ' + $m + ' letöltése (kb. 6 GB; az Ollama ellenőrzi a rétegek SHA-256-át)…')
        & $cli pull $m
        if ($LASTEXITCODE -ne 0) { throw ('ollama pull hiba: ' + $LASTEXITCODE) }
        L '  KÉSZ. Mondd: „mi van ezen a képen: C:\...\kep.jpg” (Gépház → Beállítások: model.vision; kisebb: qwen2.5vl:3b).'
    }
    Finish 'kepmodell'
}
if ($Mod -eq 'Kiwix') {
    Sec 'Kiwix telepítése (offline tudásbázis)'
    UseEnv
    Safe 'kiwix' {
        $base = 'https://download.kiwix.org/release/kiwix-tools/'
        $html = (Invoke-WebRequest -Uri $base -UseBasicParsing -TimeoutSec 30).Content
        $names = [regex]::Matches($html, 'kiwix-tools_win-(x86_64|i686)-([0-9][0-9.\-]*)\.zip(?!\.)') | ForEach-Object { $_.Value } | Sort-Object -Unique
        if (-not $names) { throw 'nem találtam Windows-csomagot a letöltőoldalon' }
        $pick = $names | Sort-Object @{ Expression = { if ($_ -like '*x86_64*') { 0 } else { 1 } } }, @{ Expression = { [version](($_ -replace '^.*-(\d+\.\d+\.\d+).*$', '$1')) }; Descending = $true } | Select-Object -First 1
        L ('  csomag: ' + $pick)
        $tmp = Join-Path $env:TEMP ('alfred-kiwix-' + [guid]::NewGuid().ToString('N').Substring(0, 8)); New-Item -ItemType Directory -Path $tmp -Force | Out-Null
        $z = Join-Path $tmp $pick
        Invoke-WebRequest -Uri ($base + $pick) -OutFile $z -UseBasicParsing -ErrorAction Stop
        $h = (Get-FileHash -Algorithm SHA256 -Path $z).Hash.ToLower()
        $exp = $null
        try { $exp = ((Invoke-WebRequest -Uri ($base + $pick + '.sha256') -UseBasicParsing -TimeoutSec 20).Content -split '\s+')[0].ToLower() } catch { }
        L ('    sha256: ' + $h)
        if ($exp) { if ($exp -ne $h) { Remove-Item $z -Force; throw 'ellenőrzőösszeg-eltérés – leállok, semmi nem került fel' }; L '    egyezik a kiadó .sha256 fájljával' }
        else { $ans = Read-Host '  A kiadó nem közöl .sha256-ot ehhez a fájlhoz. Telepítsem a fenti értékkel? (i/n)'; if ($ans -ne 'i') { throw 'kihagyva a kérésedre' } }
        $kd = Join-Path $env:ALFRED_HOME 'kiwix'; if (Test-Path $kd) { Remove-Item $kd -Recurse -Force }
        Expand-Archive -Path $z -DestinationPath $kd -Force
        try { Remove-Item $tmp -Recurse -Force } catch { }
        $exe = Get-ChildItem -Path $kd -Recurse -Filter 'kiwix-serve.exe' | Select-Object -First 1
        if (-not $exe) { throw 'a kiwix-serve.exe nincs a csomagban' }
        L ('  KÉSZ: ' + $exe.FullName + ' (GPL – külön folyamatként fut, csak 127.0.0.1-en)')
        L '  Tudásbázist (ZIM) az Alfréd → Tudásbázisok oldalon adhatsz hozzá.'
    }
    Finish 'kiwix'
}

# ---- W4.2/W4.4: telepítő (Alfred-Setup.exe) építése Inno Setuppal + pendrive, visszaolvasásos ellenőrzéssel
if ($Mod -eq 'Telepito') {
    Sec 'Telepítő készítése (Inno Setup)'
    Safe 'telepito' {
        $py = EnsurePython                                     # a beágyazott Python is a telepítőbe kerül (ellenőrzött)
        $iscc = @((Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'), (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'),
                  (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe')) | Where-Object { Test-Path $_ } | Select-Object -First 1
        if (-not $iscc) {
            $wg = Get-Command winget -ErrorAction SilentlyContinue
            if (-not $wg) { throw 'nincs Inno Setup és winget sincs: telepítsd kézzel a jrsoftware.org oldalról, majd futtasd újra' }
            $ans = Read-Host '  Az Inno Setup 6 nincs a gépen. Telepítsem a winget-tel (a winget ellenőrzi a letöltést)? (i/n)'
            if ($ans -ne 'i') { throw 'kihagyva a kérésedre' }
            & winget install --id JRSoftware.InnoSetup -e --scope user --accept-package-agreements --accept-source-agreements | Out-Null
            $iscc = @((Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'), (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe')) | Where-Object { Test-Path $_ } | Select-Object -First 1
            if (-not $iscc) { throw 'az Inno Setup telepítése után sem találom az ISCC.exe-t' }
        }
        $ver = (Select-String -Path (Join-Path $app 'alfred\__init__.py') -Pattern '__build__\s*=\s*"([^"]+)"').Matches[0].Groups[1].Value
        $out = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Alfred-telepito'
        New-Item -ItemType Directory -Path $out -Force | Out-Null
        L ('  ISCC: ' + $iscc + ' · verzió: ' + $ver)
        $r = Run $iscc @(('/DAppVer=' + $ver), ('/DSrc=' + $dir), ('/DOutDir=' + $out), '/Q', (Join-Path $dir 'installer\alfred.iss')) 900
        $exe = Join-Path $out ('Alfred-Setup-' + $ver + '.exe')
        if ($r.Code -ne 0 -or -not (Test-Path $exe)) { throw ('a fordítás nem sikerült: ' + ($r.Text -split "`n" | Select-Object -Last 5) -join ' / ') }
        $h = (Get-FileHash -Algorithm SHA256 -Path $exe).Hash.ToLower()
        Set-Content -Path ($exe + '.sha256') -Value ($h + '  ' + (Split-Path $exe -Leaf)) -Encoding ASCII
        L ('  KÉSZ: ' + $exe + ' (' + (MB (Get-Item $exe).Length) + ' MB) · SHA-256: ' + $h)
        $drv = Read-Host '  Pendrive meghajtó betűjele a másoláshoz (pl. E) – üres = kihagyom'
        if ($drv) {
            $root = ($drv.TrimEnd(':\') + ':\')
            if (-not (Test-Path $root)) { throw ('nincs ilyen meghajtó: ' + $root) }
            $dst = Join-Path $root 'Alfred'; New-Item -ItemType Directory -Path $dst -Force | Out-Null
            Get-ChildItem -Path $dst -Filter 'Alfred-Setup-*.exe*' -ErrorAction SilentlyContinue | Remove-Item -Force   # csak a saját régi telepítőnk
            Copy-Item $exe, ($exe + '.sha256'), (Join-Path $dir 'OLVASD-EL.txt'), (Join-Path $dir 'installer\ellenorzes.cmd'), (Join-Path $dir 'installer\TELEPITES-PENDRIVEROL.txt') -Destination $dst -Force
            $h2 = (Get-FileHash -Algorithm SHA256 -Path (Join-Path $dst (Split-Path $exe -Leaf))).Hash.ToLower()
            if ($h2 -ne $h) { throw 'a pendrive-ról visszaolvasott fájl NEM egyezik – a pendrive hibás lehet' }
            L ('  Pendrive: ' + $dst + ' – visszaolvasva, egyezik. Új gépen: ellenorzes.cmd (lásd TELEPITES-PENDRIVEROL.txt).')
            $om = Join-Path $env:USERPROFILE '.ollama\models'
            if (Test-Path (Join-Path $om 'manifests')) {
                $ans = Read-Host '  Másoljam a helyi Ollama-modelleket is (internet nélküli telepítéshez; több GB)? (i/n)'
                if ($ans -eq 'i') {
                    $free = (Get-PSDrive -Name $drv.TrimEnd(':\')).Free
                    $need = (Get-ChildItem -Path $om -Recurse -File | Measure-Object -Property Length -Sum).Sum
                    if ($free -lt $need) { throw ('kevés a hely a pendrive-on: ' + (MB $need) + ' MB kell, ' + (MB $free) + ' MB szabad') }
                    $r2 = Run 'robocopy.exe' @($om, (Join-Path $dst 'ollama-modellek'), '/E', '/NFL', '/NDL', '/NJH', '/NJS') 7200
                    if ($r2.Code -ge 8) { throw ('robocopy hiba: ' + $r2.Code) }
                    L ('  Modellek a pendrive-on: ' + (MB $need) + ' MB (az Ollama a betöltéskor ellenőrzi a rétegek SHA-256-át).')
                }
            }
        }
    }
    Finish 'telepito'
}

# ---- 5.0 (W4.4): visszaállítás titkosított pendrive-mentésből (a futó Alfréd előbb mentéssel leáll)
if ($Mod -eq 'Visszaallitas') {
    Sec 'Visszaállítás pendrive-mentésből (AlfredMentes\*.amb)'
    Safe 'visszaallitas' {
        $py = EnsurePython
        UseEnv
        $files = @()
        foreach ($d in (Get-PSDrive -PSProvider FileSystem)) {
            $md = Join-Path $d.Root 'AlfredMentes'
            if (Test-Path $md) { $files += @(Get-ChildItem -Path $md -Filter 'alfred-*.amb' | Where-Object { $_.Name -notlike '*.key.amb' }) }
        }
        if (-not $files) { throw 'nem találtam AlfredMentes mappát .amb mentéssel egyik meghajtón sem' }
        $files = @($files | Sort-Object Name -Descending)
        for ($i = 0; $i -lt [math]::Min($files.Count, 9); $i++) { L ('  ' + ($i + 1) + '  ' + $files[$i].FullName + '  (' + (MB $files[$i].Length) + ' MB)') }
        $v = Read-Host '  Melyiket töltsem vissza? (szám, Enter = 1, n = mégse)'
        if ($v -eq 'n') { throw 'kihagyva a kérésedre' }
        if (-not $v) { $v = '1' }
        $pick = $files[[int]$v - 1]
        if (-not $pick) { throw 'nincs ilyen sorszám' }
        $ans = Read-Host ('  A mostani adatbázis félrekerül (backup mappa), és a mentés lép a helyére. Folytassam? (i/n)')
        if ($ans -ne 'i') { throw 'kihagyva a kérésedre' }
        $tf = Join-Path $env:ALFRED_HOME 'web.token'
        if (Test-Path $tf) {
            try { Invoke-RestMethod -Uri 'http://127.0.0.1:8787/api/shell/quit' -Headers @{ Authorization = ('Bearer ' + (Get-Content $tf -Raw).Trim()) } -Method Post -Body '{}' -ContentType 'application/json' -TimeoutSec 5 | Out-Null; L '  A futó Alfréd mentéssel leállt.' } catch { }
            Start-Sleep -Seconds 4
        }
        Push-Location $app
        try { & $py -m alfred.restore $pick.FullName; $code = $LASTEXITCODE } finally { Pop-Location }
        L ('  kilépési kód: ' + $code + $(if ($code -eq 0) { ' – indítsd újra az Alfrédet (asztali ikon).' } else { ' – a mostani adatok változatlanok.' }))
    }
    Finish 'visszaallitas'
}

# ---- az eltávolító / karbantartás: a futó Alfréd mentéssel leáll (a tálca is kilép, amikor nem éri el)
if ($Mod -eq 'Leallitas') {
    UseEnv
    $tf = Join-Path $env:ALFRED_HOME 'web.token'
    if (Test-Path $tf) {
        try { Invoke-RestMethod -Uri 'http://127.0.0.1:8787/api/shell/quit' -Headers @{ Authorization = ('Bearer ' + (Get-Content $tf -Raw).Trim()) } -Method Post -Body '{}' -ContentType 'application/json' -TimeoutSec 5 | Out-Null } catch { }
        Start-Sleep -Seconds 4
    }
    try { Stop-Transcript | Out-Null } catch { }
    exit 0
}

# ---- M5.1: egy út – Python → Ollama → modell → iGPU → első kérdés → telepítés utáni ellenőrzés (M5.3)
# Minden lépés előtt a Python-oldali felmérés (--elokeszites) magyar teendőlistát ad (M5.2); blokkoló hibánál megáll.
if ($Mod -eq 'EgyUt') {
    $py = $null
    Sec '1/6 Python (beágyazott)'
    try { $py = EnsurePython; UseEnv; L ('  kész: ' + $py) } catch { L ('  ✗ ' + $_.Exception.Message); L '  Teendő: csatlakozz az internethez (első alkalommal kell), majd futtasd újra az A pontot.'; Finish 'egyut'; exit 1 }
    $pre = { Push-Location $app; $r = & $py -m alfred --elokeszites --model $Modell 2>&1; $c = $LASTEXITCODE; Pop-Location; foreach ($x in $r) { L ('  ' + $x) }; return $c }
    Sec '2/6 Felmérés (hálózat, hely, Ollama, modell)'
    $c = & $pre
    if ($c -eq 3 -and -not (Get-Command 'ollama' -ErrorAction SilentlyContinue) -and -not (Test-Path (Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'))) {
        Sec '3/6 Ollama telepítése (ollama.com, aláírás-ellenőrzéssel)'
        Safe 'ollama' {
            $f = Join-Path ([IO.Path]::GetTempPath()) 'OllamaSetup.exe'
            Invoke-WebRequest -Uri 'https://ollama.com/download/OllamaSetup.exe' -OutFile $f -UseBasicParsing -ErrorAction Stop
            $sig = Get-AuthenticodeSignature -FilePath $f
            L ('  Aláírás: ' + $sig.Status + ' | ' + $(if ($sig.SignerCertificate) { ($sig.SignerCertificate.Subject -split ',')[0] } else { 'nincs' }))
            if ($sig.Status -ne 'Valid' -or ($sig.SignerCertificate.Subject -notmatch 'Ollama')) { L '  Az aláírás nem az Ollamáé: NEM telepítem.'; return }
            Start-Process -FilePath $f -ArgumentList '/SILENT' -Wait
            for ($i = 0; $i -lt 30; $i++) { try { Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 2 | Out-Null; break } catch { Start-Sleep -Seconds 2 } }
        }
        $c = & $pre
    }
    if ($c -eq 3) { L ''; L 'Blokkoló teendő van (fent). Elvégzése után futtasd újra: menu.cmd → A.'; Finish 'egyut'; exit 1 }
    Sec '4/6 Modell'
    $cli = (Get-Command 'ollama' -ErrorAction SilentlyContinue).Source; if (-not $cli) { $cli = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe' }
    Safe 'modell' { & $cli pull $Modell; if ($LASTEXITCODE -ne 0) { throw ('ollama pull hiba: ' + $LASTEXITCODE) }; L ('  kész: ' + $Modell) }
    Sec '5/6 Integrált GPU'
    if ([Environment]::GetEnvironmentVariable('OLLAMA_VULKAN', 'User') -ne '1') {
        [Environment]::SetEnvironmentVariable('OLLAMA_VULKAN', '1', 'User'); [Environment]::SetEnvironmentVariable('OLLAMA_IGPU_ENABLE', '1', 'User')
        L '  beállítva (OLLAMA_VULKAN=1, OLLAMA_IGPU_ENABLE=1) – az Ollama a következő indításkor használja (menu 7 azonnal újraindítja).'
    } else { L '  már be van kapcsolva' }
    Sec '6/6 Első kérdés és ellenőrzés'
    Push-Location $app
    $r = & $py -m alfred --gyors --model $Modell --once 'Szia! Mutatkozz be egy mondatban.' 2>&1; foreach ($x in $r) { L ('  ' + $x) }
    $r = & $py -m alfred --model $Modell --telepites-ellenorzes 2>&1; foreach ($x in $r) { L ('  ' + $x) }
    Pop-Location
    L ''; L 'Kész. A jelentés a Gépházban is látszik (Telepítés utáni ellenőrzés). Indítás: menu.cmd → 4 vagy H.'
    Finish 'egyut'
    exit 0
}

# ---- M1.2: hordozható indítás (Alfred-hordozhato.cmd): Python és Ollama a meghajtóról, telepítés nélkül
if ($Mod -eq 'Hordozhato') {
    if (-not (Test-Path (Join-Path $dir 'hordozhato.flag'))) { Set-Content -Path (Join-Path $dir 'hordozhato.flag') -Value 'hordozható mód' -Encoding UTF8 }
    UseEnv
    L ('Hordozható mód: az adatok helye ' + (Split-Path $env:ALFRED_DATA) + ' (semmi nem kerül a gép profiljába).')
    $q = Split-Path -Qualifier $dir
    $oll = @((Join-Path $dir 'ollama\ollama.exe'), (Join-Path ($q + '\') 'Alfred\ollama\ollama.exe')) | Where-Object { Test-Path $_ } | Select-Object -First 1
    $up = $false; try { Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 2 | Out-Null; $up = $true } catch { }
    if ($up) { L 'Az Ollama már fut ezen a gépen – azt használom (a modellek helye akkor a gépé).' }
    elseif ($oll) {
        $env:OLLAMA_HOST = '127.0.0.1:11434'
        Start-Process -FilePath $oll -ArgumentList 'serve' -WindowStyle Hidden
        L ('Ollama indítva a meghajtóról: ' + $oll + ' | modellek: ' + $env:OLLAMA_MODELS)
        for ($i = 0; $i -lt 30; $i++) { try { Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 2 | Out-Null; break } catch { Start-Sleep -Seconds 1 } }
    } else {
        L 'Nincs Ollama a meghajtón. Teendő: töltsd le az ollama-windows-amd64.zip-et (ollama.com/download, „Standalone CLI”),'
        L ('és csomagold ki ide: ' + (Join-Path $dir 'ollama')); L 'Addig az Alfréd modell nélkül indul (emlékeztetők, jegyzetek mennek).'
    }
    $Mod = 'Helyi'
}

# ---- tartós futások (nincs jelentés, a konzol a felület) -------------------------------------------
if ($Mod -in @('Helyi', 'Telefon', 'TelefonServe', 'Biztonsagos')) {
    try {
        $py = EnsurePython
        UseEnv
        $ts = FindTailscale
        if ($Mod -ne 'Helyi') {
            if (-not $ts) { L 'A Tailscale nincs telepítve: futtasd előbb a meres-menü 1-es pontját.'; throw 'nincs tailscale' }
            $inf = TsInfo
            if (-not $inf -or $inf.BackendState -ne 'Running') { L 'A Tailscale nem fut / nincs bejelentkezve: futtasd az 1-es pontot.'; throw 'tailscale nem fut' }
        }
        if ($Mod -eq 'TelefonServe') {
            $sv = Run $ts @('serve', '--bg', '8787') 30
            L ('tailscale serve: ' + ($sv.Text -replace "`r?`n", ' / '))
            if ($sv.Text -match 'https://login\.tailscale\.com\S*' ) { L ''; L 'A tailnetben még nincs engedélyezve a Serve/HTTPS. Nyisd meg a fenti linket, kapcsold be, majd indítsd újra ezt a pontot.'; L 'Ha nem megy, használd a 6-os pontot (HTTP, PIN): az nem kér HTTPS-t.'; throw 'serve nincs engedélyezve' }
            $argl = @('-m', 'alfred', '--telefon', '--serve', '--gyors', '--model', $Modell)
        } elseif ($Mod -eq 'Telefon') { $argl = @('-m', 'alfred', '--telefon', '--gyors', '--model', $Modell) }
        elseif ($Mod -eq 'Biztonsagos') { $argl = @('-m', 'alfred', '--web', '--biztonsagos', '--gyors', '--model', $Modell) }
        else { $argl = @('-m', 'alfred', '--web', '--gyors', '--model', $Modell) }
        if ($Mod -in @('Helyi', 'Biztonsagos')) {
            $edge = EdgePath
            $tokf = Join-Path $env:ALFRED_HOME 'web.token'
            $prof = ''; if ($env:ALFRED_PORTABLE -eq '1') { $prof = EdgeProfile }      # M1.2: hordozható módban a böngészőprofil is a meghajtón
            Start-Job -ScriptBlock { param($e, $t, $pf) Start-Sleep -Seconds 6; if ($e -and (Test-Path $t)) { $tk = (Get-Content $t -Raw).Trim(); $al = @('--app=http://127.0.0.1:8787/?t=' + $tk); if ($pf) { $al += @('--user-data-dir=' + $pf, '--no-first-run') }; Start-Process -FilePath $e -ArgumentList $al } } -ArgumentList $edge, $tokf, $prof | Out-Null
        }
        L ''
        L ('Indítás: python ' + ($argl -join ' '))
        L 'Leállítás: Ctrl+C ebben az ablakban (az Alfréd mentéssel zár).'
        L ''
        & $py @argl
    } catch { L ('HIBA: ' + $_.Exception.Message) }
    try { Stop-Transcript | Out-Null } catch { }
}
