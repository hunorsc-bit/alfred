# Alfréd tálca (W4.1): állapotikon, menü (Megnyitás, STOP, Automatikus indítás, Kilépés), Windows-értesítés.
# Indítás: inditas-alfred.vbs (konzolablak nélkül). Egy példány: a második indítás csak az ablakot nyitja meg.
# A mag ablak nélkül fut (pythonw -m alfred --hatter); a tálca a helyi API-t kérdezi (tokennel, csak 127.0.0.1).
param([switch]$NoWindow, [string]$Modell = 'qwen3:4b', [int]$Port = 8787)
$ErrorActionPreference = 'Continue'
$dir = $PSScriptRoot; if (-not $dir) { $dir = Split-Path -Parent $MyInvocation.MyCommand.Path }
$app = Join-Path $dir 'app'
$env:ALFRED_HOME = Join-Path $env:APPDATA 'Alfred'
$env:ALFRED_DATA = Join-Path $env:LOCALAPPDATA 'Alfred\data'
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
function OpenWindow {
    $t = Token; if (-not $t) { return }
    $url = $base + '/?t=' + $t
    $e = EdgePath
    if ($e) { Start-Process -FilePath $e -ArgumentList @(('--app=' + $url), ('--user-data-dir=' + (Join-Path $env:LOCALAPPDATA 'Alfred\edge-profil')), '--no-first-run', '--window-size=1280,800') }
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
$IC = @{ 'kész' = (MakeIcon '#16a34a'); 'dolgozik' = (MakeIcon '#2563eb'); 'jóváhagyásra vár' = (MakeIcon '#d97706');
         'riasztás' = (MakeIcon '#dc2626'); 'nem fut' = (MakeIcon '#6b7280') }

$ni = New-Object System.Windows.Forms.NotifyIcon
$ni.Icon = $IC['kész']; $ni.Text = 'Alfréd'; $ni.Visible = $true
$menu = New-Object System.Windows.Forms.ContextMenuStrip
$mOpen = $menu.Items.Add('Megnyitás'); $mOpen.Font = New-Object System.Drawing.Font($mOpen.Font, [System.Drawing.FontStyle]::Bold)
$mStart = $menu.Items.Add('Alfréd indítása')
$mStop = $menu.Items.Add('STOP (vészleállítás)')
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
$mAuto = New-Object System.Windows.Forms.ToolStripMenuItem('Indítás bejelentkezéskor'); $mAuto.Checked = (AutoOn); [void]$menu.Items.Add($mAuto)
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
$mUpd = $menu.Items.Add('Frissítés (a Letöltések mappából)')
$mMaint = $menu.Items.Add('Karbantartás (menü)')
[void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
$mQuit = $menu.Items.Add('Kilépés (mentéssel)')
$ni.ContextMenuStrip = $menu

$mOpen.add_Click({ OpenWindow })
$ni.add_DoubleClick({ OpenWindow })
$ni.add_BalloonTipClicked({ OpenWindow })
$mStart.add_Click({ if (-not (CoreUp)) { [void](StartCore) } })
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
if (-not (Test-Path (LnkPath 'programs'))) { try { MakeLnk 'programs' '' } catch { } }    # Start menü + Ctrl+Alt+A
try { FrissitoCsere } catch { }
try { DesktopIcons } catch { }
$mUpd.add_Click({
    $fc = Join-Path $root 'frissites.cmd'
    if (Test-Path $fc) { Start-Process -FilePath $fc -WorkingDirectory $root }
    else { [System.Windows.Forms.MessageBox]::Show('Nem találom a frissítőt: ' + $fc, 'Alfréd') | Out-Null }
})
$mMaint.add_Click({ Start-Process -FilePath (Join-Path $dir 'menu.cmd') -WorkingDirectory $dir })

$script:wasUp = $false; $script:fails = 0; $script:restarts = @()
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
        $script:wasUp = $true; $script:fails = 0
    } catch {
        $ni.Icon = $IC['nem fut']; $ni.Text = 'Alfréd – nem fut (jobb klikk: indítás)'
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
try { $mtx.ReleaseMutex() } catch { }
