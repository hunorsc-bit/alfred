# Alfréd tálca (W4.1): állapotikon, menü (Megnyitás, STOP, Automatikus indítás, Kilépés), Windows-értesítés.
# Indítás: inditas-alfred.vbs (konzolablak nélkül). Egy példány: a második indítás csak az ablakot nyitja meg.
# A mag ablak nélkül fut (pythonw -m alfred --hatter); a tálca a helyi API-t kérdezi (tokennel, csak 127.0.0.1).
param([switch]$NoWindow, [string]$Modell = 'qwen3:4b', [int]$Port = 8787)
$ErrorActionPreference = 'Continue'
$dir = $PSScriptRoot; if (-not $dir) { $dir = Split-Path -Parent $MyInvocation.MyCommand.Path }
$app = Join-Path $dir 'app'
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
if (-not (UsePortable)) {
$env:ALFRED_HOME = Join-Path $env:APPDATA 'Alfred'
$env:ALFRED_DATA = Join-Path $env:LOCALAPPDATA 'Alfred\data'
}
$env:PYTHONUTF8 = '1'; $env:PYTHONIOENCODING = 'utf-8'
Set-Location ([IO.Path]::GetTempPath())          # ne fogjuk az aktualis mappát (a frissítő átnevezi)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$base = 'http://127.0.0.1:' + $Port

function Token { $f = Join-Path $env:ALFRED_HOME 'web.token'; if (Test-Path $f) { return (Get-Content $f -Raw).Trim() }; return $null }
function Api([string]$path, [string]$method = 'GET') {
    $t = Token; if (-not $t) { throw 'nincs token' }
    $h = @{ Authorization = ('Bearer ' + $t) }
    if ($method -eq 'POST') { return Invoke-RestMethod -Uri ($base + $path) -Headers $h -Method Post -Body '{}' -ContentType 'application/json' -TimeoutSec 5 }
    return Invoke-RestMethod -Uri ($base + $path) -Headers $h -TimeoutSec 3
}
function ApiPost([string]$path, $obj, [int]$timeout = 60) {
    $t = Token; if (-not $t) { throw 'nincs token' }
    $h = @{ Authorization = ('Bearer ' + $t) }
    $json = [System.Text.Encoding]::UTF8.GetBytes(($obj | ConvertTo-Json -Compress))
    return Invoke-RestMethod -Uri ($base + $path) -Headers $h -Method Post -Body $json -ContentType 'application/json; charset=utf-8' -TimeoutSec $timeout
}
function CoreUp { try { Api '/api/state' | Out-Null; return $true } catch { return $false } }
function StartCore {
    $pyw = Join-Path $dir 'py\pythonw.exe'
    if (-not (Test-Path $pyw)) { [System.Windows.Forms.MessageBox]::Show('A beágyazott Python hiányzik. Futtasd egyszer: menu.cmd -> 2 (tesztek).', 'Alfréd') | Out-Null; return $false }
    Start-Process -FilePath $pyw -ArgumentList @('-m', 'alfred', '--hatter', '--gyors', '--model', $Modell, '--port', $Port) -WorkingDirectory $app -WindowStyle Hidden
    for ($i = 0; $i -lt 60; $i++) { Start-Sleep -Milliseconds 500; if (CoreUp) { return $true } }
    [System.Windows.Forms.MessageBox]::Show('Az Alfréd nem indult el 30 mp alatt. Napló: ' + (Join-Path $env:ALFRED_DATA 'alfred-hatter.log'), 'Alfréd') | Out-Null
    return $false
}
function EdgePath {
    foreach ($c in @((Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'), (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe'))) { if (Test-Path $c) { return $c } }
    return $null
}
function OpenWindow([string]$hash = '') {
    $t = Token; if (-not $t) { return }
    $url = $base + '/?t=' + $t + $hash
    $e = EdgePath
    if ($e) { Start-Process -FilePath $e -ArgumentList @(('--app=' + $url), ('--user-data-dir=' + (EdgeProfile)), '--no-first-run', '--window-size=1280,800') }
    else { Start-Process $url }
}
function LnkPath([string]$where) {
    if ($where -eq 'startup') { return Join-Path ([Environment]::GetFolderPath('Startup')) 'Alfred.lnk' }
    return Join-Path ([Environment]::GetFolderPath('Programs')) 'Alfred.lnk'
}
function MakeLnk([string]$where, [string]$arg) {
    $ws = New-Object -ComObject WScript.Shell
    $l = $ws.CreateShortcut((LnkPath $where))
    $l.TargetPath = Join-Path $env:WINDIR 'System32\wscript.exe'
    $l.Arguments = '"' + (Join-Path $dir 'inditas-alfred.vbs') + '"' + $arg
    $l.WorkingDirectory = [IO.Path]::GetTempPath()
    $l.Description = 'Alfréd – helyi asszisztens'
    if ($where -eq 'programs') { $l.Hotkey = 'CTRL+ALT+A' }
    $l.Save()
}
function AutoOn { return (Test-Path (LnkPath 'startup')) }
$root = Split-Path -Parent $dir                   # C:\Alfred (az aktualis mappa szülője)
function DeskLnk([string]$name, [string]$target, [string]$arguments, [string]$wd, [string]$ico, [string]$desc) {
    $p = Join-Path ([Environment]::GetFolderPath('Desktop')) ($name + '.lnk')
    $ws = New-Object -ComObject WScript.Shell
    $l = $ws.CreateShortcut($p)
    $l.TargetPath = $target; $l.Arguments = $arguments; $l.WorkingDirectory = $wd; $l.Description = $desc
    if (Test-Path $ico) { $l.IconLocation = $ico + ',0' }
    $l.Save()
}
function DesktopIcons {
    # 3.21: két ikon az asztalon: „Alfréd” (indít/megnyit) és „Alfréd frissítése” (frissites.cmd); csak ha még nincsenek
    $desk = [Environment]::GetFolderPath('Desktop')
    if (-not (Test-Path (Join-Path $desk 'Alfréd.lnk'))) {
        DeskLnk 'Alfréd' (Join-Path $env:WINDIR 'System32\wscript.exe') ('"' + (Join-Path $dir 'inditas-alfred.vbs') + '"') ([IO.Path]::GetTempPath()) (Join-Path $dir 'alfred.ico') 'Alfréd indítása / megnyitása (Ctrl+Alt+A)'
    }
    $tc = Join-Path $dir 'telefon.cmd'                 # 8.07: telefon csatlakoztatása egy lépésben
    if ((Test-Path $tc) -and -not (Test-Path (Join-Path $desk 'Alfréd – telefon.lnk'))) {
        DeskLnk 'Alfréd – telefon' $tc '' $dir (Join-Path $dir 'alfred.ico') 'Telefon csatlakoztatása: Tailscale, HTTPS, új PIN és az iPhone-lépések'
    }
    $fc = Join-Path $root 'frissites.cmd'
    if ((Test-Path $fc) -and -not (Test-Path (Join-Path $desk 'Alfréd frissítése.lnk'))) {
        DeskLnk 'Alfréd frissítése' $fc '' $root (Join-Path $dir 'alfred-frissites.ico') 'Az Alfréd frissítése a Letöltések mappában lévő csomagból'
    }
}
function FrissitoVer([string]$f) {
    if (-not (Test-Path $f)) { return 0 }
    $m = Select-String -Path $f -Pattern 'frissito-(\d+)\.(\d+)' | Select-Object -First 1
    if (-not $m) { return 0 }
    return [int]$m.Matches[0].Groups[1].Value * 100 + [int]$m.Matches[0].Groups[2].Value
}
function FrissitoCsere {
    # 3.21: ha a C:\Alfred-ben régebbi frissítő van, mint a csomagban, lecseréli (a futó frissítőt nem érinti: az indításkor fut)
    $cel = Join-Path $root 'frissites.ps1'; $uj = Join-Path $dir 'frissito\frissites.ps1'
    if ((Test-Path $cel) -and (Test-Path $uj) -and ((FrissitoVer $uj) -gt (FrissitoVer $cel))) {
        Copy-Item $uj $cel -Force
        Copy-Item (Join-Path $dir 'frissito\frissites.cmd') (Join-Path $root 'frissites.cmd') -Force
    }
}

# ---- egy példány
$created = $false
$mtx = New-Object System.Threading.Mutex($true, 'Local\AlfredTray', [ref]$created)
if (-not (CoreUp)) { if (-not (StartCore)) { if (-not $created) { exit } } }
if (-not $NoWindow) { OpenWindow }
if (-not $created) { exit }                       # a tálca már fut: csak az ablakot nyitottuk meg

# ---- ikonok
function MakeIcon([string]$hex) {
    $bmp = New-Object System.Drawing.Bitmap 32, 32
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::Transparent)
    $g.FillEllipse((New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml($hex))), 1, 1, 30, 30)
    $f = New-Object System.Drawing.Font('Segoe UI', 17, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center; $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $g.DrawString('A', $f, [System.Drawing.Brushes]::White, (New-Object System.Drawing.RectangleF(0, 0, 32, 32)), $sf)
    $g.Dispose()
    return [System.Drawing.Icon]::FromHandle($bmp.GetHicon())
}
# 7.0: a medve-jel állapotonként (app\alfred\brand\talca-*.ico); ha hiányzik, a régi rajzolt ikon
function LoadIcon([string]$file, [string]$hex) {
    $p = Join-Path $dir ('app\alfred\brand\talca-' + $file + '.ico')
    if (Test-Path $p) {
        try { return New-Object System.Drawing.Icon($p, [System.Windows.Forms.SystemInformation]::SmallIconSize) } catch { }
    }
    return MakeIcon $hex
}
$IC = @{ 'kész' = (LoadIcon 'kesz' '#16a34a'); 'dolgozik' = (LoadIcon 'dolgozik' '#2563eb'); 'jóváhagyásra vár' = (LoadIcon 'jovahagyasra-var' '#d97706');
         'riasztás' = (LoadIcon 'riasztas' '#dc2626'); 'nem fut' = (LoadIcon 'nem-fut' '#6b7280') }

$ni = New-Object System.Windows.Forms.NotifyIcon
$ni.Icon = $IC['kész']; $ni.Text = 'Alfréd'; $ni.Visible = $true
$menu = New-Object System.Windows.Forms.ContextMenuStrip
$mOpen = $menu.Items.Add('Megnyitás'); $mOpen.Font = New-Object System.Drawing.Font($mOpen.Font, [System.Drawing.FontStyle]::Bold)
$mWake = $menu.Items.Add('Megjöttem – teljes indítás')
$mPhone = $menu.Items.Add('Telefon: cím és PIN')
$mPhoneLink = $menu.Items.Add('Telefon csatlakoztatása… (új PIN)')
$mPhoneLink.add_Click({ $tc = Join-Path $dir 'telefon.cmd'; if (Test-Path $tc) { Start-Process -FilePath $tc -WorkingDirectory $dir } })
$mStart = $menu.Items.Add('Alfréd indítása')
$mStop = $menu.Items.Add('STOP (vészleállítás)')
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
$mAuto = New-Object System.Windows.Forms.ToolStripMenuItem('Indítás bejelentkezéskor'); $mAuto.Checked = (AutoOn); [void]$menu.Items.Add($mAuto)
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
$mUpd = $menu.Items.Add('Frissítés (a Letöltések mappából)')
$mMaint = $menu.Items.Add('Karbantartás (menü)')
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
$mQuit = $menu.Items.Add('Kilépés (mentéssel)')
$mEject = $null; if ($env:ALFRED_PORTABLE -eq '1') { $mEject = $menu.Items.Add('Biztonságos leállítás (pendrive kihúzása előtt)') }
$ni.ContextMenuStrip = $menu

$mOpen.add_Click({ OpenWindow })
$mWake.add_Click({
    # W12: „megjött apu” a tálcáról – a teljes rendszer indul, az ablak a töltőképernyőn nyílik
    if (-not (CoreUp)) { if (-not (StartCore)) { return } }
    try { ApiPost '/api/wake' @{ source = 'tálca' } 10 | Out-Null } catch { }
    OpenWindow '#/boot'
})
$ni.add_DoubleClick({ OpenWindow })
$ni.add_BalloonTipClicked({ OpenWindow })
$mStart.add_Click({ if (-not (CoreUp)) { [void](StartCore) } })
$mPhone.add_Click({
    try {
        $ph = (Api '/api/shell/poll').phone
        if ($ph -and $ph.pin) {
            $u = [string]$ph.url; if (-not $u) { $u = 'a gép Tailscale-címe' }
            [void][System.Windows.Forms.MessageBox]::Show("Telefonon nyisd meg:`n$u`n`nPIN: $($ph.pin)`n`n(Telefononként egyszer kell; újraindításkor új PIN készül.)", 'Alfréd – telefon')
        } else {
            [void][System.Windows.Forms.MessageBox]::Show("A telefonos elérés még nincs bekapcsolva.`nKapcsold be a Tailscale-t ezen a gépen, majd tálca → 'Megjöttem – teljes indítás'.`nKézzel: menu.cmd → 5.", 'Alfréd – telefon')
        }
    } catch { [void][System.Windows.Forms.MessageBox]::Show('Az Alfréd nem fut.', 'Alfréd – telefon') }
})
$mStop.add_Click({ try { $r = Api '/api/stop' 'POST'; $ni.ShowBalloonTip(4000, 'Alfréd', [string]$r.text, [System.Windows.Forms.ToolTipIcon]::Warning) } catch { } })
$mAuto.add_Click({
    try {
        if (AutoOn) { Remove-Item (LnkPath 'startup') -Force } else { MakeLnk 'startup' ' -NoWindow' }
    } catch { [System.Windows.Forms.MessageBox]::Show('Nem sikerült: ' + $_.Exception.Message, 'Alfréd') | Out-Null }
    $mAuto.Checked = (AutoOn)
})
$mQuit.add_Click({
    try { Api '/api/shell/quit' 'POST' | Out-Null } catch { }
    $timer.Stop(); $ni.Visible = $false; $ni.Dispose()
    [System.Windows.Forms.Application]::Exit()
})
if ($mEject) { $mEject.add_Click({
    # M1.3: mentés + adatbázis-lezárás (WAL-checkpoint), majd a meghajtóról futó Ollama leállítása – utána kihúzható
    try { Api '/api/shell/quit' 'POST' | Out-Null } catch { }
    for ($i = 0; $i -lt 40 -and (CoreUp); $i++) { Start-Sleep -Milliseconds 500 }
    $q = Split-Path -Qualifier $dir
    Get-Process -Name 'ollama*' -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith($q, [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { try { $_.CloseMainWindow() | Out-Null; if (-not $_.WaitForExit(5000)) { $_.Kill() } } catch { } }
    [System.Windows.Forms.MessageBox]::Show('Az Alfréd mentett és leállt. A pendrive most már biztonságosan kihúzható (a Windows „Hardver biztonságos eltávolítása” is használható).', 'Alfréd') | Out-Null
    $timer.Stop(); $ni.Visible = $false; $ni.Dispose()
    [System.Windows.Forms.Application]::Exit()
}) }
if (-not (Test-Path (LnkPath 'programs'))) { try { MakeLnk 'programs' '' } catch { } }    # Start menü + Ctrl+Alt+A
try { FrissitoCsere } catch { }
try { DesktopIcons } catch { }
$mUpd.add_Click({
    $fc = Join-Path $root 'frissites.cmd'
    if (Test-Path $fc) { Start-Process -FilePath $fc -WorkingDirectory $root }
    else { [System.Windows.Forms.MessageBox]::Show('Nem találom a frissítőt: ' + $fc, 'Alfréd') | Out-Null }
})
$mMaint.add_Click({ Start-Process -FilePath (Join-Path $dir 'menu.cmd') -WorkingDirectory $dir })

# W11: vágólap-csiszoló – Ctrl+Alt+P: a vágólap szövegét udvarias magyar üzleti hangra csiszolja, és visszateszi
Add-Type -ReferencedAssemblies System.Windows.Forms -TypeDefinition @"
using System; using System.Windows.Forms; using System.Runtime.InteropServices;
public class AlfredHotKey : NativeWindow, IDisposable {
  [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr h, int id, uint mod, uint vk);
  [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h, int id);
  public event EventHandler Pressed; public bool Ok;
  int id;
  public AlfredHotKey(int id, uint mod, uint vk) { this.id = id; CreateHandle(new CreateParams()); Ok = RegisterHotKey(Handle, id, mod, vk); }
  protected override void WndProc(ref Message m) { if (m.Msg == 0x0312 && Pressed != null) Pressed(this, EventArgs.Empty); base.WndProc(ref m); }
  public void Dispose() { UnregisterHotKey(Handle, id); DestroyHandle(); }
}
"@
function PolishClipboard {
    try {
        $txt = [System.Windows.Forms.Clipboard]::GetText()
        if ([string]::IsNullOrWhiteSpace($txt)) { $ni.ShowBalloonTip(3000, 'Alfréd', 'A vágólap üres – előbb másold ki a szöveget (Ctrl+C).', [System.Windows.Forms.ToolTipIcon]::Info); return }
        $ni.ShowBalloonTip(2000, 'Alfréd', 'Csiszolom a szöveget…', [System.Windows.Forms.ToolTipIcon]::Info)
        $r = ApiPost '/api/shell/polish' @{ text = $txt }
        if ($r.text) { [System.Windows.Forms.Clipboard]::SetText([string]$r.text); $ni.ShowBalloonTip(4000, 'Alfréd', 'Kész: a csiszolt szöveg a vágólapon (Ctrl+V).', [System.Windows.Forms.ToolTipIcon]::Info) }
    } catch { $ni.ShowBalloonTip(4000, 'Alfréd', 'A csiszolás nem sikerült (fut az Alfréd?).', [System.Windows.Forms.ToolTipIcon]::Warning) }
}
$script:hk = $null
try { $script:hk = New-Object AlfredHotKey -ArgumentList 1, 0x4003, 0x50; if ($script:hk.Ok) { $script:hk.add_Pressed({ PolishClipboard }) } } catch { }

# W12: fülhallgató lejátszás/szünet gombja (médiagomb) = kérdezés hangmódban. Csak ha a Gépházban be van kapcsolva;
# amíg be van jegyezve, a gomb a zenét nem állítja meg (a Windows nekünk adja).
$script:mk = $null
function MediaKey([bool]$on) {
    if ($on -and -not $script:mk) {
        try {
            $k = New-Object AlfredHotKey -ArgumentList 2, 0x4000, 0xB3
            if ($k.Ok) { $k.add_Pressed({ try { ApiPost '/api/shell/voice/press' @{} 5 | Out-Null } catch { } }); $script:mk = $k } else { $k.Dispose() }
        } catch { }
    } elseif (-not $on -and $script:mk) { try { $script:mk.Dispose() } catch { }; $script:mk = $null }
}

$script:wasUp = $false; $script:fails = 0; $script:restarts = @(); $script:pinShown = ''
$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 3000
$timer.add_Tick({
    try {
        $p = Api '/api/shell/poll'
        $st = [string]$p.state
        $key = $st; if ($p.level -eq 'critical') { $key = 'riasztás' }
        if (-not $IC.ContainsKey($key)) { $key = 'kész' }
        $ni.Icon = $IC[$key]
        $txt = 'Alfréd – ' + $st; if ($p.unread -gt 0) { $txt += ' (' + $p.unread + ' olvasatlan)' }
        $ni.Text = $txt.Substring(0, [Math]::Min(63, $txt.Length))
        $mStart.Enabled = $false; $mStop.Enabled = $true
        $ts = @($p.toasts)
        if ($ts.Count -gt 0) {
            $msg = $ts[$ts.Count - 1]; if ($ts.Count -gt 1) { $msg = $msg + ' (és még ' + ($ts.Count - 1) + ')' }
            $ni.ShowBalloonTip(6000, 'Alfréd', $msg, [System.Windows.Forms.ToolTipIcon]::Info)
        }
        if ($p.phone -and $p.phone.pin -and ([string]$p.phone.pin -ne [string]$script:pinShown)) {
            $script:pinShown = [string]$p.phone.pin
            $ni.ShowBalloonTip(8000, 'Alfréd – telefon', ('Telefonról elérhető. PIN: ' + $p.phone.pin + '  (tálca → Telefon: cím és PIN)'), [System.Windows.Forms.ToolTipIcon]::Info)
        }
        MediaKey ([bool]$p.voice_button)
        if ([string]$p.open -eq 'boot') { OpenWindow '#/boot' }
        $script:wasUp = $true; $script:fails = 0
    } catch {
        $ni.Icon = $IC['nem fut']; $ni.Text = 'Alfréd – nem fut (jobb klikk: indítás)'
        MediaKey $false
        $mStart.Enabled = $true; $mStop.Enabled = $false
        # W8 őrkutya: ha a mag VÁRATLANUL állt le (nem Kilépés/frissítés), óránként legfeljebb 3-szor újraindítja
        $script:fails = [int]$script:fails + 1
        if ($script:wasUp -and $script:fails -eq 3) {
            $flag = Join-Path $env:ALFRED_DATA 'alfred-quit.flag'
            $intended = $false
            if (Test-Path $flag) { $intended = ((Get-Date) - (Get-Item $flag).LastWriteTime).TotalMinutes -lt 5 }
            $script:restarts = @($script:restarts | Where-Object { $_ -gt (Get-Date).AddHours(-1) })
            if (-not $intended -and $script:restarts.Count -lt 3) {
                $script:restarts += (Get-Date)
                if (StartCore) { $ni.ShowBalloonTip(5000, 'Alfréd', 'Az Alfréd váratlanul leállt, újraindítottam.', [System.Windows.Forms.ToolTipIcon]::Warning) }
            } elseif ($intended) { $script:wasUp = $false }
        }
    }
})
$timer.Start()
[System.Windows.Forms.Application]::Run()
try { if ($script:hk) { $script:hk.Dispose() } } catch { }
try { if ($script:mk) { $script:mk.Dispose() } } catch { }
try { $mtx.ReleaseMutex() } catch { }
